import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter

from .evidence import run_counts, save_json
from .packager import write_lf

DOCKER_BIN = Path(r"C:\Users\piyus\AppData\Local\Programs\DockerDesktop\resources\bin")


class GateRejected(RuntimeError):
    def __init__(self, message: str, **details):
        super().__init__(message)
        self.details = details


def harbor_env():
    env = os.environ.copy()
    if shutil.which("docker", path=env.get("PATH", "")) is None:
        env["PATH"] = str(DOCKER_BIN) + os.pathsep + env.get("PATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    # Harbor's local nop/oracle have no reason to inherit provider credentials.
    env.pop("GROQ_API_KEY", None)
    return env


def harbor_command(args: list[str], log: Path):
    result = subprocess.run(["harbor", *args], env=harbor_env(), capture_output=True,
                            encoding="utf-8", errors="replace")
    write_lf(log, result.stdout + result.stderr)
    if result.returncode:
        raise GateRejected(f"Harbor {args[0]} exited {result.returncode}; see {log.name}")
    return result.stdout


def lint(task: Path, log: Path):
    findings = json.loads(harbor_command(["lint", "--json", str(task.resolve())], log))
    if findings != []:
        raise GateRejected("Harbor lint yielded findings")


def parse_reward(directory: Path) -> float:
    values = []
    try:
        reward_json = directory / "reward.json"
        reward_txt = directory / "reward.txt"
        if reward_json.is_file():
            data = json.loads(reward_json.read_bytes())
            values.append(data["reward"])
        if reward_txt.is_file():
            values.append(float(reward_txt.read_text(encoding="utf-8").strip()))
    except (KeyError, TypeError, ValueError) as exc:
        raise GateRejected("Malformed Harbor reward") from exc
    if not values or any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1
                         for v in values):
        raise GateRejected("Missing, null, non-finite, or out-of-range Harbor reward")
    if any(value != values[0] for value in values):
        raise GateRejected("Conflicting Harbor reward files")
    return float(values[0])


def enforce_gate(mode: str, reward: float, report: dict, feature: set[str], regression: set[str]):
    if mode not in {"nop", "oracle", "mutant"}:
        raise ValueError("Unknown gate mode")
    if (not feature or not regression or feature & regression or
            report.get("pytest_exit") not in (0, 1) or
            report.get("collection_errors") != [] or report.get("unexpected_cases") != []):
        raise GateRejected(f"{mode}: collection or execution failure")
    actual = report.get("feature")
    regressions = report.get("regression")
    if (not isinstance(actual, dict) or set(actual) != feature
            or not isinstance(regressions, dict) or set(regressions) != regression
            or any(value != "passed" for value in regressions.values())):
        raise GateRejected(f"{mode}: missing cases or regression failure")
    if any(value not in {"passed", "assertion_failed"} for value in actual.values()):
        raise GateRejected(f"{mode}: a feature case did not execute behaviorally")
    expected = sum(value == "passed" for value in actual.values()) / len(actual)
    if reward != expected or report["pytest_exit"] != int(expected < 1):
        raise GateRejected(f"{mode}: case results and reward disagree")
    if ((mode == "nop" and reward != 0.0) or (mode == "oracle" and reward != 1.0)
            or (mode == "mutant" and reward >= 1.0)):
        raise GateRejected(f"{mode}: unexpected reward {reward}")


def run_gate(task: Path, mode: str, output: Path, *, cleanup: bool = True):
    started = perf_counter()
    agent = "nop" if mode == "nop" else "oracle"
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)
    log = output.with_suffix(".log")
    command_error = None
    try:
        resolved_task = task.resolve()
        if " " in str(resolved_task):
            with tempfile.TemporaryDirectory(prefix="harbor-task-") as tmp:
                staged_task = Path(tmp) / resolved_task.name
                shutil.copytree(resolved_task, staged_task)
                harbor_command(["run", "-p", str(staged_task), "-a", agent, "-k", "1",
                                "-o", str(output.resolve()), "--delete" if cleanup else "--no-delete", "-y"], log)
        else:
            harbor_command(["run", "-p", str(resolved_task), "-a", agent, "-k", "1",
                            "-o", str(output.resolve()), "--delete" if cleanup else "--no-delete", "-y"], log)
    except GateRejected as exc:
        command_error = exc
    report = None
    reward = None
    try:
        reports = [path for path in output.rglob("cases.json") if path.parent.name == "verifier"]
        if len(reports) != 1:
            if command_error is not None:
                raise command_error
            raise GateRejected(f"{mode}: expected exactly one Harbor verifier case report")
        report = json.loads(reports[0].read_bytes())
        reward = parse_reward(reports[0].parent)
        feature = {row["nodeid"] for row in json.loads((task / "tests/fail_to_pass.json").read_bytes())}
        regression = set(json.loads((task / "tests/pass_to_pass.json").read_bytes()))
        enforce_gate(mode, reward, report, feature, regression)
        if command_error is not None:
            raise command_error
    except (GateRejected, ValueError, TypeError, KeyError) as exc:
        duration = round(perf_counter() - started, 3)
        exit_code = report.get("pytest_exit") if isinstance(report, dict) else None
        exceptions = report.get("exception_types", {}) if isinstance(report, dict) else {}
        exception_counts = {}
        for phases in exceptions.values():
            for name in phases.values():
                exception_counts[name] = exception_counts.get(name, 0) + 1
        details = {"mode": mode, "reward": reward, "pytest_exit": exit_code,
                   "exception_counts": exception_counts}
        if isinstance(report, dict):
            details["failing_cases"] = [
                k for group in ("regression", "feature")
                for k, v in (report.get(group) or {}).items() if v != "passed"
            ]
        if reports:
            stdout_file = reports[0].parent / "test-stdout.txt"
            if stdout_file.is_file():
                details["stdout_tail"] = stdout_file.read_text(encoding="utf-8", errors="replace")[-1500:]
        if mode == "mutant" and reward == 1.0:
            details["classification"] = "mutant_survived"
        message = str(exc) if isinstance(exc, GateRejected) else f"{mode}: malformed verifier evidence"
        save_json(output.with_suffix(".failure.json"), {
            **details, "message": message, "duration_seconds": duration, "cases": report,
        })
        raise GateRejected(message, **details) from None
    result = {
        "mode": mode, "reward": reward, "cases": report, "counts": run_counts(report),
        "duration_seconds": round(perf_counter() - started, 3),
    }
    save_json(output.with_suffix(".gate.json"), result)
    return result


def validate_pair(task: Path, output: Path, *, cleanup: bool = False, run_lint: bool = True,
                  save_pair: bool = True):
    started = perf_counter()
    if run_lint:
        lint(task, output / "lint.log")
    results = []
    failures = {}
    observed = {}
    for mode in ("nop", "oracle"):
        try:
            result = run_gate(task, mode, output / mode, cleanup=cleanup)
            results.append(result)
            observed[mode] = result["reward"]
        except GateRejected as exc:
            failures[mode] = exc
            observed[mode] = exc.details.get("reward")
    if failures:
        save_json(output / "pair-failure.json", {
            "observed": observed,
            "duration_seconds": round(perf_counter() - started, 3),
            "failures": {mode: {**exc.details, "message": str(exc)} for mode, exc in failures.items()},
        })
        first = next(iter(failures.values()))
        raise GateRejected(str(first), **first.details, observed=observed) from None
    if save_pair:
        save_json(output / "gates.json", results)
    return results


def validate_task(task: Path, mutants: list[dict], output: Path):
    patches = [mutant["patch"] for mutant in mutants]
    reference = (task / "solution/reference.patch").read_text(encoding="utf-8")
    if len(set(patches)) < 2 or len(patches) != len(set(patches)) or reference in patches:
        raise GateRejected("Require at least two distinct non-reference mutants")
    results = validate_pair(task, output, cleanup=True, save_pair=False)
    for number, mutant in enumerate(mutants, 1):
        variant = output / "mutation-tasks" / f"mutant-{number}"
        shutil.copytree(task, variant)
        write_lf(variant / "solution/reference.patch", mutant["patch"])
        result = run_gate(variant, "mutant", output / f"mutant-{number}")
        results.append({**result, "requirement": mutant["requirement"], "rationale": mutant["rationale"]})
    save_json(output / "gates.json", results)
    return results
