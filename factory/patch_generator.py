import ast
import re
import tempfile
from pathlib import Path

from pydantic import ConfigDict, Field

from .repo_indexer import git, prompt_context
from .spec_generator import ContractModel, TaskSpec, render_instruction


class SourceEdit(ContractModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    path: str = Field(pattern=r"^src/click/[a-zA-Z0-9_]+\.py$")
    before: str = Field(min_length=1)
    after: str


class PatchPlan(ContractModel):
    edits: list[SourceEdit] = Field(min_length=1, max_length=24)


EDIT_INSTRUCTIONS = (
    "Return exact before/after text replacements in existing src/click/*.py files. "
    "Each before block must occur exactly once at its step. Include whatever imports "
    "are required and preserve unrelated behavior and existing style. Keep edits small. "
    "If adding a parameter to Option/Argument/Parameter in core.py, declare it explicitly on "
    "Option.__init__ / Argument.__init__ as well as Parameter.__init__ (not only via **attrs), "
    "and check if decorators.py also needs to accept/forward it. No changes to tests, configuration, "
    "security features or dependencies."
)


def build_patch(repo: Path, base_commit: str, plan: PatchPlan, *, starting_patch: str | None = None):
    if not re.fullmatch(r"[0-9a-f]{40}", base_commit):
        raise ValueError("Invalid base commit")
    with tempfile.TemporaryDirectory(prefix="innodata-patch-") as folder:
        root = Path(folder)
        worktree = root / "checkout"
        patch_file = root / "input.patch"
        git(repo, "-c", "core.autocrlf=false", "worktree", "add", "--detach", str(worktree), base_commit)
        try:
            if starting_patch is not None:
                patch_file.write_text(starting_patch, encoding="utf-8", newline="\n")
                git(worktree, "apply", "--check", str(patch_file))
                git(worktree, "apply", str(patch_file))
            for edit in plan.edits:
                path = worktree / edit.path
                if not path.is_file() or path.is_symlink():
                    raise ValueError(f"Source edit path unavailable: {edit.path}")
                source = path.read_text(encoding="utf-8")
                if source.count(edit.before) == 1 and edit.before != edit.after:
                    changed = source.replace(edit.before, edit.after, 1)
                else:
                    # Fallback: match ignoring trailing whitespace per line if unique.
                    src_lines = source.splitlines(keepends=True)
                    norm_src = [line.rstrip() for line in src_lines]
                    norm_before = [line.rstrip() for line in edit.before.splitlines()]
                    matches = [
                        i for i in range(len(norm_src) - len(norm_before) + 1)
                        if norm_before and norm_src[i:i + len(norm_before)] == norm_before
                    ]
                    if len(matches) != 1 or edit.before == edit.after:
                        # Second fallback: match ignoring blank lines in before/source if unique.
                        src_nonempty = [(idx, line.rstrip()) for idx, line in enumerate(src_lines) if line.strip()]
                        before_nonempty = [line.rstrip() for line in edit.before.splitlines() if line.strip()]
                        nonempty_matches = [
                            (src_nonempty[j][0], src_nonempty[j + len(before_nonempty) - 1][0])
                            for j in range(len(src_nonempty) - len(before_nonempty) + 1)
                            if before_nonempty and [x[1] for x in src_nonempty[j:j + len(before_nonempty)]] == before_nonempty
                        ]
                        if len(nonempty_matches) != 1 or edit.before == edit.after:
                            raise ValueError(
                                f"Source edit is ambiguous or a no-op: {edit.path} "
                                f"(matches={len(nonempty_matches)}, before={edit.before[:120]!r})"
                            )
                        start_idx, end_idx = nonempty_matches[0]
                        replacement = edit.after if edit.after.endswith("\n") else edit.after + "\n"
                        changed = "".join(src_lines[:start_idx]) + replacement + "".join(src_lines[end_idx + 1:])
                    else:
                        idx = matches[0]
                        replacement = edit.after if edit.after.endswith("\n") else edit.after + "\n"
                        changed = "".join(src_lines[:idx]) + replacement + "".join(src_lines[idx + len(norm_before):])
                compile(changed, edit.path, "exec")
                path.write_text(changed, encoding="utf-8", newline="\n")
            patch = git(worktree, "diff", "--no-ext-diff", "--binary", "HEAD", "--", "src/click").stdout
            if not patch.strip() or patch == starting_patch:
                raise ValueError("Patch has no distinct changes")
            git(worktree, "restore", "--source=HEAD", "--worktree", "--", "src/click")
            patch_file.write_text(patch, encoding="utf-8", newline="\n")
            git(worktree, "apply", "--check", str(patch_file))
            return patch
        finally:
            git(repo, "worktree", "remove", "--force", str(worktree))


def _focus_sources(repo: Path, base_commit: str, baseline_symbols: list[str]) -> dict[str, str]:
    refs = list(baseline_symbols)
    if any(r.startswith("src/click/core.py::") for r in refs):
        for extra in ("src/click/core.py::Parameter.__init__", "src/click/core.py::Option.__init__"):
            if extra not in refs:
                refs.append(extra)
    if any(r.startswith("src/click/shell_completion.py::") for r in refs):
        for extra in ("src/click/shell_completion.py::CompletionItem.__init__", "src/click/shell_completion.py::ShellComplete.get_completions"):
            if extra not in refs:
                refs.append(extra)
    sources: dict[str, str] = {}
    cached: dict[str, str] = {}
    for ref in refs:
        if "::" not in ref:
            continue
        path, sym = ref.split("::", 1)
        if not path.startswith("src/click/") or not path.endswith(".py"):
            continue
        if path not in cached:
            res = git(repo, "show", f"{base_commit}:{path}", check=False)
            cached[path] = res.stdout if res.returncode == 0 else ""
        text = cached[path]
        if not text:
            continue
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        parts = sym.split(".")
        for node in tree.body:
            if len(parts) == 1 and getattr(node, "name", None) == parts[0]:
                seg = ast.get_source_segment(text, node)
                if seg:
                    sources[ref] = seg[:6000]
            elif len(parts) == 2 and isinstance(node, ast.ClassDef) and node.name == parts[0]:
                for child in node.body:
                    if getattr(child, "name", None) == parts[1]:
                        seg = ast.get_source_segment(text, child)
                        if seg:
                            sources[ref] = seg[:6000]
    return sources


def generate_patch(client, repo: Path, repo_index: dict, spec: TaskSpec, instruction: str, *,
                   retry_feedback: dict | None = None):
    if instruction != render_instruction(spec):
        raise ValueError("Instruction differs from the locked specification")
    focus = _focus_sources(repo, repo_index["base_commit"], spec.baseline_symbols)
    plan = client.ask(
        "patch",
        "Implement the locked public API and all requirements against the provided pinned source. "
        + EDIT_INSTRUCTIONS,
        {
            "repo_index": prompt_context(repo_index, "patch", spec.baseline_symbols),
            **({"focused_sources": focus} if focus else {}),
            "spec": spec.model_dump(),
            "instruction": instruction,
            **({"retry_feedback": retry_feedback} if retry_feedback else {}),
        },
        PatchPlan,
    )
    return build_patch(repo, repo_index["base_commit"], plan)
