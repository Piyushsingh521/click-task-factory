import ast
import re
import subprocess
import tomllib
from collections import Counter
from pathlib import Path

AXES = {
    "parameter-dependencies": ("param", "option", "argument", "convert", "required", "callback", "parse"),
    "input-sources": ("envvar", "default_map", "parameter_source", "consume_value", "prompt"),
    "help-output": ("help", "format", "echo", "usage", "formatter"),
    "completion": ("complete", "completion"),
    "testing-sessions": ("clirunner", "invoke", "isolation", "isolated_filesystem", "result", "testing"),
}
LICENSE = "BSD-3-Clause"


def git(repo: Path, *args: str, check: bool = True):
    return subprocess.run(
        ["git", "-c", "safe.directory=*", "-c", "core.autocrlf=false", "-C", str(repo), *args],
        check=check, capture_output=True, encoding="utf-8", errors="replace",
    )


def verify_baseline(repo: Path, base_commit: str):
    if not re.fullmatch(r"[0-9a-f]{40}", base_commit):
        raise ValueError("base_commit must be a full lowercase 40-character SHA")
    root = Path(git(repo, "rev-parse", "--show-toplevel").stdout.strip()).resolve()
    if root != repo.resolve():
        raise ValueError("Expected the root of the Click checkout")
    if git(repo, "rev-parse", "HEAD").stdout.strip() != base_commit:
        raise ValueError("Click checkout does not match base_commit")
    if git(repo, "status", "--porcelain", "--untracked-files=all").stdout.strip():
        raise ValueError("Click checkout must be clean")
    project = tomllib.loads(git(repo, "show", f"{base_commit}:pyproject.toml").stdout)["project"]
    license_text = git(repo, "show", f"{base_commit}:LICENSE.txt").stdout
    if (project.get("name") != "click" or project.get("license") != LICENSE
            or 'Neither the name' not in license_text
            or 'Redistribution and use' not in license_text):
        raise ValueError("Expected Click with its BSD-3-Clause license")
    return {"base_commit": base_commit, "license": LICENSE, "version": project["version"]}


def build_index(repo: Path, base_commit: str):
    provenance = verify_baseline(repo, base_commit)
    axis_entries = {axis: [] for axis in AXES}
    envvar_evidence = []
    for pattern in ("src/click/*.py", "tests/*.py"):
        for file in sorted(repo.glob(pattern)):
            path = file.relative_to(repo).as_posix()
            source = git(repo, "show", f"{base_commit}:{path}").stdout
            tree = ast.parse(source, filename=path)
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    entries = [(node.name, node)]
                    entries.extend((f"{node.name}.{child.name}", child) for child in node.body
                                   if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)))
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    entries = [(node.name, node)]
                else:
                    continue
                for name, item in entries:
                    doc = ast.get_docstring(item) or ""
                    tokens = Counter(re.findall(r"[a-z_]+", f"{path} {name} {doc[:450]}".lower()))
                    row = {
                        "path": path, "symbol": name, "line": item.lineno,
                        "end_line": item.end_lineno, "summary": doc.split("\n\n", 1)[0][:300],
                    }
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        row["signature"] = f"({ast.unparse(item.args)})"
                    for axis, terms in AXES.items():
                        score = sum(count for token, count in tokens.items()
                                    if any(term in token for term in terms))
                        if score:
                            axis_entries[axis].append((score, row))
                    if path == "src/click/core.py" and name == "Parameter.resolve_envvar_value":
                        excerpt = ast.get_source_segment(source, item)
                        if not excerpt or "for envvar in self.envvar" not in excerpt:
                            raise ValueError("Could not verify envvar sequence resolution")
                        envvar_evidence.append({**row, "implementation": excerpt})
    if not envvar_evidence:
        raise ValueError("Missing first-match envvar baseline evidence")
    return {
        **provenance,
        "axes": {axis: [row for _, row in sorted(entries, key=lambda pair: -pair[0])]
                 for axis, entries in axis_entries.items()},
        "existing_behaviors": [{
            "behavior": "envvar=[...] uses the first non-empty environment variable in list order, without aggregation.",
            "evidence": envvar_evidence,
        }],
    }


def axis_context(repo: Path, index: dict, axis: str):
    entries = index["axes"][axis]
    selected = []
    for prefix, limit in (("src/", 10), ("tests/", 4)):
        selected.extend(row for row in entries if row["path"].startswith(prefix))
        if prefix == "src/":
            selected = selected[:limit]
        else:
            selected = selected[:10 + limit]
    snippets = []
    cached = {}
    for row in selected:
        path = row["path"]
        if path not in cached:
            cached[path] = git(repo, "show", f"{index['base_commit']}:{path}").stdout.splitlines()
        start = row["line"] - 1
        max_lines = 120 if path.startswith("src/") else 20
        max_chars = 6000 if path.startswith("src/") else 600
        excerpt = "\n".join(cached[path][start:min(row["end_line"], start + max_lines)])[:max_chars]
        snippets.append({**row, "source": excerpt})
    return {
        "axis": axis, "base_commit": index["base_commit"],
        "existing_behaviors": index["existing_behaviors"],
        "symbols": snippets,
        "upstream_tests": list(dict.fromkeys(
            f"{row['path']}::{row['symbol'].replace('.', '::')}"
            for row in entries if row["path"].startswith("tests/")
            and row["symbol"].split(".")[-1].startswith("test_")
        ))[:25],
    }



def prompt_context(index: dict, stage: str, baseline_symbols=()):
    """Keep enough source evidence for each stage without sending the full axis index."""
    limits = {"spec": (8, 480, 3500), "tests": (8, 200, 1400),
              "patch": (12, 4500, 28000), "mutants": (6, 1200, 6000)}
    limit, per_symbol, remaining = limits[stage]
    focused = set(baseline_symbols)
    rows = sorted(index["symbols"],
                  key=lambda row: f"{row['path']}::{row['symbol']}" not in focused)
    symbols = []
    for row in rows[:limit]:
        excerpt = row.get("source", "")[:min(per_symbol, remaining)]
        remaining -= len(excerpt)
        symbols.append({**row, "summary": row["summary"][:160], "source": excerpt})
    return {
        "axis": index["axis"],
        "base_commit": index["base_commit"],
        "existing_behaviors": [
            row if stage == "spec" else {"behavior": row["behavior"]}
            for row in index["existing_behaviors"]
        ],
        "symbols": symbols,
        "upstream_tests": index["upstream_tests"][:28] if stage == "tests" else [],
    }
