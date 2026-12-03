import argparse
import json
import subprocess
import sys
from pathlib import Path
from time import perf_counter, time_ns

from .evidence import (compare_replay, ensure_manual_fixes, gate_rewards, record_acceptance,
                       save_json, saved_gates, traceability)
from .harbor_runner import GateRejected, validate_pair, validate_task
from .llm_client import LLMClient, LLMError, ProviderConfigurationError, ProviderRateLimitError
from .mutator import generate_mutants
from .packager import package_task
from .patch_generator import generate_patch
from .repo_indexer import AXES, axis_context, build_index
from .spec_generator import generate_spec, render_instruction
from .test_generator import generate_tests

RETRYABLE = (ValueError, SyntaxError, subprocess.CalledProcessError, GateRejected, LLMError)


def rejection_reason(stage: str, exc: Exception):
    reason = {"stage": stage, "exception_type": type(exc).__name__}
    if isinstance(exc, GateRejected):
        reason.update(exc.details)
        reason["message"] = str(exc)
    elif isinstance(exc, subprocess.CalledProcessError):
        args = exc.cmd if isinstance(exc.cmd, list) else []
        operation = args[5] if len(args) > 5 and args[0] == "git" else "subprocess"
        reason.update(operation=operation, exit_code=exc.returncode)
        if operation == "apply":
            stderr = exc.stderr or ""
            reason["message"] = ("Git could not apply the patch to the pinned source."
                                 if "patch does not apply" in stderr else
                                 "Git rejected the patch. Check its target paths and diff context.")
    elif isinstance(exc, LLMError):
        reason["message"] = str(exc)
    elif isinstance(exc, SyntaxError):
        reason["line"] = exc.lineno
    elif isinstance(exc, ValueError):
        reason["message"] = str(exc) or {
            "spec": "Check the selected axis, upstream symbol citations, and consecutive requirement IDs.",
            "tests": "Check public API usage, requirement coverage, and the upstream and legacy test IDs.",
            "reference patch": "Check exact before/after source matches and reject ambiguous or unchanged edits.",
            "mutants": "Check that mutations target known requirements and produce distinct applicable patches.",
        }.get(stage, "Candidate validation failed.")
    return reason


def feedback_stage(reason: dict):
    if reason["stage"] != "Harbor gates":
        return reason["stage"]
    return {"nop": "tests", "oracle": "reference patch", "mutant": "mutants"}.get(reason.get("mode"))


def generate_one(root, repo, sha, context, client, output, max_retries):
    axis = context["axis"]
    feedback = None
    cached_spec = None
    cached_bundle = None
    cached_patch = None
    prior_patch = None
    for attempt in range(1, max_retries + 2):
        run = output / f"attempt-{attempt:02d}"
        staged = run / "pending-task"
        rejected = root / "rejected" / run.relative_to(root / "evidence/runs")
        started = perf_counter()
        stage = "spec"

        def stage_feedback(name):
            if feedback is None or feedback_stage(feedback) != name:
                return {}
            payload = {key: value for key, value in feedback.items() if key != 'observed'}
            if name == "reference patch" and prior_patch:
                payload["prior_patch"] = prior_patch
            return {"retry_feedback": payload}

        try:
            if cached_spec is None:
                cached_spec = generate_spec(client, context, **stage_feedback(stage))
                cached_bundle = None
                cached_patch = None
            spec = cached_spec
            instruction = render_instruction(spec)
            destination = root / "tasks" / spec.slug
            if destination.exists():
                raise ValueError("Generated slug already exists")
            stage = "tests"
            if cached_bundle is None:
                cached_bundle = generate_tests(client, context, spec, instruction, **stage_feedback(stage))
            bundle = cached_bundle
            stage = "reference patch"
            if cached_patch is None:
                cached_patch = generate_patch(client, repo, context, spec, instruction, **stage_feedback(stage))
            patch = cached_patch
            stage = "mutants"
            mutants = generate_mutants(client, repo, context, spec, patch, **stage_feedback(stage))
            stage = "package"
            package_task(staged, repo, sha, root / "evidence/harbor-task-schema.json", spec, bundle, patch)
            traceability(staged)
            stage = "Harbor gates"
            results = validate_task(staged, mutants, run)
        except RETRYABLE as exc:
            feedback = rejection_reason(stage, exc)
            failed_stage = feedback_stage(feedback)
            if failed_stage == "spec":
                cached_spec = cached_bundle = cached_patch = None
            elif failed_stage == "tests":
                cached_bundle = None
                cached_patch = None
            elif failed_stage == "reference patch":
                prior_patch = cached_patch
                cached_patch = None
            save_json(rejected / "rejection.json", {
                "axis": axis, "attempt": attempt, "max_retries": max_retries,
                "reason": feedback, "duration_seconds": round(perf_counter() - started, 3),
                "evidence": run.relative_to(root).as_posix(),
            })
            if staged.exists():
                staged.rename(rejected / "package")
            print(f"Rejected {axis} attempt {attempt} at {stage}: {rejected.relative_to(root)}",
                  file=sys.stderr, flush=True)
            if isinstance(exc, (ProviderConfigurationError, ProviderRateLimitError)):
                raise
            continue
        except Exception as exc:
            save_json(rejected / "rejection.json", {
                "axis": axis, "attempt": attempt, "reason": rejection_reason(stage, exc),
                "duration_seconds": round(perf_counter() - started, 3),
                "evidence": run.relative_to(root).as_posix(),
            })
            if staged.exists():
                staged.rename(rejected / "package")
            raise

        destination.parent.mkdir(parents=True, exist_ok=True)
        staged.rename(destination)
        record_acceptance(root, destination, run, results, perf_counter() - started)
        print(f"Accepted {spec.slug}: {(run / 'gates.json').relative_to(root)}", flush=True)
        return destination
    return None


def generate(root: Path, axes: list[str], seed: int, temperature: float, *,
             count: int | None = None, max_retries: int = 3):
    evidence = root / "evidence"
    baseline = json.loads((evidence / "baseline.json").read_bytes())
    if baseline.get("status") != "passed" or baseline.get("pytest", {}).get("status") != "passed":
        raise ValueError("Complete the Phase 0 baseline proof before generating tasks")
    if not axes or (count is not None and count < 1) or max_retries < 0:
        raise ValueError("Expected axes, a positive count, and a non-negative retry budget")
    ensure_manual_fixes(root)
    repo = root / "vendor/click"
    sha = baseline["repository"]["base_commit"]
    index = build_index(repo, sha)
    output = evidence / "runs" / f"generation-{time_ns()}"
    save_json(output / "repo-index.json", index)
    client = LLMClient(evidence / "model-usage.jsonl", seed=seed, temperature=temperature)
    requested = len(axes) if count is None else count
    accepted = []
    contexts = {}
    # Try each selected axis before repeating an axis for an explicit larger count.
    for slot in range(max(requested, len(axes))):
        axis = axes[slot % len(axes)]
        if axis not in contexts:
            contexts[axis] = axis_context(repo, index, axis)
        task = generate_one(root, repo, sha, contexts[axis], client,
                            output / f"{slot + 1:02d}-{axis}", max_retries)
        if task is not None:
            accepted.append(task)
        if len(accepted) == requested:
            break
    if len(accepted) != requested:
        raise RuntimeError(f"Accepted {len(accepted)}/{requested} tasks within the retry budget. "
                           f"See {output.relative_to(root)} and rejected/{output.name}.")
    return accepted


def replay(root: Path, tasks_dir: Path, *, cleanup: bool = True):
    tasks = sorted(path for path in tasks_dir.iterdir() if path.is_dir()
                   and (path / "task.toml").is_file())
    if not tasks:
        raise ValueError(f"No published tasks in {tasks_dir}")
    output = root / "evidence/runs" / f"replay-{time_ns()}"
    results = {}
    for task in tasks:
        prior = None
        fresh = None
        expected = None
        observed = None
        failures = []
        try:
            prior = saved_gates(root, task)
            expected = gate_rewards(prior)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            failures.append(rejection_reason("saved replay evidence", exc))
        try:
            fresh = validate_pair(task, output / task.name, cleanup=cleanup, run_lint=False)
            observed = gate_rewards(fresh)
        except (OSError, ValueError, TypeError, KeyError, GateRejected) as exc:
            reason = rejection_reason("replay", exc)
            observed = reason.pop("observed", None)
            failures.append(reason)
        if failures:
            results[task.name] = {"matched": False, "expected": expected,
                                  "observed": observed, "failures": failures}
        else:
            results[task.name] = compare_replay(prior, fresh)
    save_json(output / "comparison.json", results)
    print(f"Replay evidence: {output / 'comparison.json'}")
    return all(result["matched"] for result in results.values())


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or (argv[0].startswith("-") and argv[0] not in {"--help", "-h"}):
        argv.insert(0, "generate")
    parser = argparse.ArgumentParser(description="Generate, validate, or replay Click tasks.")
    subcommands = parser.add_subparsers(dest="command", required=True)
    generation = subcommands.add_parser("generate")
    generation.add_argument("--axis", action="append", choices=AXES)
    generation.add_argument("--count", type=int, help="Number of accepted tasks to produce.")
    generation.add_argument("--seed", type=int, default=42)
    generation.add_argument("--temperature", type=float, default=0.0)
    generation.add_argument("--max-retries", type=int, default=3, help="Retries after the first attempt.")
    validation = subcommands.add_parser("validate")
    validation.add_argument("task_dir", type=Path)
    validation.add_argument("--cleanup", action=argparse.BooleanOptionalAction, default=False)
    replay_parser = subcommands.add_parser("replay")
    replay_parser.add_argument("--tasks-dir", type=Path, default=Path("tasks"))
    replay_parser.add_argument("--cleanup", action=argparse.BooleanOptionalAction, default=True)
    for command in (generation, validation, replay_parser):
        command.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "generate":
            axes = list(dict.fromkeys(args.axis or AXES))
            generate(root, axes, args.seed, args.temperature, count=args.count, max_retries=args.max_retries)
        elif args.command == "validate":
            task = (root / args.task_dir).resolve()
            output = root / "evidence/runs" / f"validation-{time_ns()}" / task.name
            validate_pair(task, output, cleanup=args.cleanup)
            print(f"Validation evidence: {output / 'gates.json'}")
        else:
            return int(not replay(root, (root / args.tasks_dir).resolve(), cleanup=args.cleanup))
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
