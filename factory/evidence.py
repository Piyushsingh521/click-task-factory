import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

MANUAL_FIXES = """# Manual fixes

- Phase 0 installed less in the Click baseline Docker image so pager tests can run.
- The baseline and task images use Click's upstream pytest addopts (the 'not stress' selection).
- Phase 2 candidate retries are automated. Record any manual changes to an individual task here.
"""


def read_json(path: Path):
    return json.loads(path.read_bytes())


def save_json(path: Path, value):
    save_text(path, json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def save_text(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(content.encode("utf-8"))
        except BaseException:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def ensure_manual_fixes(root: Path):
    path = root / "docs/manual_fixes.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(MANUAL_FIXES)
    except FileExistsError:
        pass


def traceability(task: Path):
    spec = read_json(task / "spec.json")
    cases = read_json(task / "tests/fail_to_pass.json")
    requirements = {row["id"]: {"id": row["id"], "behavior": row["behavior"], "tests": []}
                    for row in spec["requirements"]}
    for case in cases:
        for requirement in dict.fromkeys(case["requirements"]):
            if requirement not in requirements:
                raise ValueError(f"Unknown requirement: {requirement}")
            requirements[requirement]["tests"].append(case["nodeid"])
    if not requirements or any(not row["tests"] for row in requirements.values()):
        raise ValueError("Every locked requirement must have a feature test")
    return {"slug": spec["slug"], "axis": spec["axis"], "requirements": list(requirements.values())}


def gate_rewards(gates: list[dict]):
    rewards = {}
    for gate in gates:
        mode, reward = gate["mode"], gate["reward"]
        if mode not in {"nop", "oracle"}:
            continue
        if (mode in rewards or type(reward) not in (float, int)
                or not math.isfinite(reward) or not 0 <= reward <= 1):
            raise ValueError(f"Invalid or duplicate saved reward for {mode}")
        rewards[mode] = reward
    if set(rewards) != {"nop", "oracle"}:
        raise ValueError("Expected one nop and one oracle reward")
    return rewards


def compare_replay(saved: list[dict], fresh: list[dict]):
    expected = gate_rewards(saved)
    observed = gate_rewards(fresh)
    return {"matched": expected == observed, "expected": expected, "observed": observed}


def run_counts(cases: dict):
    return {group: {"passed": sum(outcome == "passed" for outcome in cases[group].values()),
                    "total": len(cases[group])}
            for group in ("feature", "regression")}


def record_acceptance(root: Path, task: Path, output: Path, gates: list[dict], elapsed: float):
    trace = traceability(task)
    if trace["slug"] != task.name:
        raise ValueError("Task directory and spec slug must match")
    gate_rewards(gates)
    trace["gates_file"] = (output / "gates.json").relative_to(root).as_posix()
    trace["duration_seconds"] = round(elapsed, 3)
    trace["gates"] = [
        {**{key: row[key] for key in ("mode", "reward", "duration_seconds")},
         "counts": run_counts(row["cases"])}
        for row in gates
    ]
    save_json(root / "evidence/traceability" / f"{task.name}.json", trace)
    update_matrix(root)


def update_matrix(root: Path):
    lines = [
        "# Task validation summary", "",
        "Each gate shows reward, feature and regression counts, and elapsed seconds.", "",
        "| Task | Axis | Nop | Oracle | Mutants | Attempt elapsed |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for path in sorted((root / "evidence/traceability").glob("*.json")):
        row = read_json(path)
        formatted = {"nop": [], "oracle": [], "mutant": []}
        for gate in row["gates"]:
            f = gate["counts"]["feature"]
            r = gate["counts"]["regression"]
            formatted[gate["mode"]].append(
                f"{gate['reward']:g} (F {f['passed']}/{f['total']}, "
                f"R {r['passed']}/{r['total']}, {gate['duration_seconds']:.3f}s)"
            )
        nop, oracle, mutants = ("; ".join(formatted[mode]) for mode in ("nop", "oracle", "mutant"))
        lines.append(f"| {row['slug']} | {row['axis']} | {nop} | {oracle} | {mutants} | "
                     f"{row['duration_seconds']:.3f}s |")
    save_text(root / "evidence/summary_matrix.md", "\n".join(lines) + "\n")


def saved_gates(root: Path, task: Path):
    trace_path = root / "evidence/traceability" / f"{task.name}.json"
    if not trace_path.exists():
        return read_json(task / "gates.json")
    path = (root / read_json(trace_path)["gates_file"]).resolve()
    if not path.is_relative_to((root / "evidence").resolve()):
        raise ValueError("Saved gate evidence must be inside evidence/")
    return read_json(path)
