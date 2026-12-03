import json
from pathlib import Path

import pytest

from factory import __main__ as cli
from factory import harbor_runner
from factory.evidence import (compare_replay, ensure_manual_fixes, record_acceptance,
                              save_json, saved_gates, traceability)
from factory.harbor_runner import GateRejected

from .fixtures import spec_fixture


def prepare_task(task):
    spec = spec_fixture()
    save_json(task / "spec.json", spec.model_dump())
    save_json(task / "tests/fail_to_pass.json", [
        {"nodeid": "test_a", "requirements": ["REQ-1", "REQ-2"]},
        {"nodeid": "test_b", "requirements": ["REQ-2"]},
    ])
    (task / "task.toml").touch()
    return spec


def gate(mode, reward, outcome):
    return {"mode": mode, "reward": reward, "duration_seconds": 1.25, "cases": {
        "feature": {"test_a": outcome, "test_b": "passed" if reward else outcome},
        "regression": {"legacy": "passed"},
    }}


def test_evidence_traceability_counts_and_matrix(scratch_path):
    task = scratch_path / "tasks/packaging-fixture"
    spec = prepare_task(task)
    output = scratch_path / "evidence/runs/example"
    gates = [gate("nop", 0, "assertion_failed"), gate("oracle", 1, "passed"),
             gate("mutant", .5, "assertion_failed")]
    save_json(output / "gates.json", gates)
    record_acceptance(scratch_path, task, output, gates, 5.125)
    trace = json.loads((scratch_path / "evidence/traceability/packaging-fixture.json").read_bytes())
    assert trace["requirements"] == [
        {"id": "REQ-1", "behavior": spec.requirements[0].behavior, "tests": ["test_a"]},
        {"id": "REQ-2", "behavior": spec.requirements[1].behavior, "tests": ["test_a", "test_b"]},
    ]
    assert trace["gates"][2]["counts"] == {
        "feature": {"passed": 1, "total": 2}, "regression": {"passed": 1, "total": 1},
    }
    assert saved_gates(scratch_path, task) == gates
    matrix = (scratch_path / "evidence/summary_matrix.md").read_text()
    assert "packaging-fixture" in matrix and "0.5 (F 1/2, R 1/1, 1.250s)" in matrix
    assert "5.125s" in matrix


def test_unmapped_requirement_is_rejected(scratch_path):
    prepare_task(scratch_path)
    save_json(scratch_path / "tests/fail_to_pass.json", [{"nodeid": "test_a", "requirements": ["REQ-1"]}])
    with pytest.raises(ValueError, match="Every locked requirement"):
        traceability(scratch_path)


def test_manual_fix_log_is_idempotent(scratch_path):
    ensure_manual_fixes(scratch_path)
    log = scratch_path / "docs/manual_fixes.md"
    original = log.read_text()
    assert "installed less" in original and "addopts" in original
    log.write_text(original + "Manual entry.\n")
    ensure_manual_fixes(scratch_path)
    assert "Manual entry." in log.read_text()


def test_retry_regenerates_blind_and_records_failure(scratch_path, monkeypatch):
    tests_feedback = []
    patch_feedback = []
    spec = spec_fixture()

    def gen_tests(client, repo_index, locked, instruction, *, retry_feedback=None):
        tests_feedback.append(retry_feedback)

    def gen_patch(client, repo, repo_index, locked, instruction, *, retry_feedback=None):
        patch_feedback.append(retry_feedback)
        return ""

    def fail_then_pass(task, mutants, output):
        if output.name == "attempt-01":
            raise GateRejected("nop: a feature case did not execute behaviorally", mode="nop",
                               exception_counts={"TypeError": 2, "AssertionError": 1})
        gates = [gate("nop", 0, "assertion_failed"), gate("oracle", 1, "passed")]
        save_json(output / "gates.json", gates)
        return gates

    monkeypatch.setattr(cli, "generate_spec", lambda *_: spec)
    monkeypatch.setattr(cli, "generate_tests", gen_tests)
    monkeypatch.setattr(cli, "generate_patch", gen_patch)
    monkeypatch.setattr(cli, "generate_mutants", lambda *_: [])
    monkeypatch.setattr(cli, "package_task", lambda task, *_: prepare_task(task))
    monkeypatch.setattr(cli, "validate_task", fail_then_pass)
    out = scratch_path / "evidence/runs/round/slot"
    task = cli.generate_one(scratch_path, scratch_path, "sha", {"axis": spec.axis},
                            object(), out, max_retries=1)
    attempt = scratch_path / "rejected/round/slot/attempt-01"
    reason = json.loads((attempt / "rejection.json").read_bytes())["reason"]
    assert reason["exception_counts"] == {"TypeError": 2, "AssertionError": 1}
    assert tests_feedback == [None, reason]
    assert patch_feedback == [None, None]
    assert (attempt / "package/task.toml").exists()
    assert task == scratch_path / "tasks/packaging-fixture"


def test_retry_budget_logs_every_attempt(scratch_path, monkeypatch):
    sent = []

    def fail(client, context, *, retry_feedback=None):
        sent.append(retry_feedback)
        raise ValueError("invalid model response")

    monkeypatch.setattr(cli, "generate_spec", fail)
    out = scratch_path / "evidence/runs/round/slot"
    assert cli.generate_one(scratch_path, scratch_path, "sha", {"axis": "completion"},
                            object(), out, max_retries=2) is None
    assert len(sent) == 3 and sent[2]["stage"] == "spec"
    assert len(list((scratch_path / "rejected").rglob("rejection.json"))) == 3
    assert not (scratch_path / "tasks").exists()


def test_replay_detects_drift_and_checks_all_tasks(scratch_path, monkeypatch):
    tasks_dir = scratch_path / "tasks"
    for name, oracle in (("alpha", 1.0), ("beta", .5)):
        task = tasks_dir / name
        task.mkdir(parents=True)
        (task / "task.toml").touch()
        save_json(task / "gates.json", [gate("nop", 0, "assertion_failed"), gate("oracle", oracle, "passed")])
    checked = []

    def fresh(task, output, *, cleanup, run_lint):
        checked.append(task.name)
        assert cleanup and not run_lint
        return [gate("oracle", 1, "passed"), gate("nop", 0, "assertion_failed")]

    monkeypatch.setattr(cli, "validate_pair", fresh)
    assert not cli.replay(scratch_path, tasks_dir)
    assert checked == ["alpha", "beta"]
    comparison = next((scratch_path / "evidence/runs").rglob("comparison.json"))
    evidence = json.loads(comparison.read_bytes())
    assert evidence["alpha"]["matched"]
    assert evidence["beta"] == {"matched": False, "expected": {"nop": 0, "oracle": .5},
                                "observed": {"nop": 0, "oracle": 1}}


def test_replay_rejects_duplicate_saved_modes():
    with pytest.raises(ValueError, match="duplicate"):
        compare_replay([{"mode": "nop", "reward": 0}] * 2, [])


@pytest.mark.parametrize(("cleanup", "flag"), [(False, "--no-delete"), (True, "--delete")])
def test_validate_pair_runs_lint_and_both_gates(scratch_path, monkeypatch, cleanup, flag):
    task = scratch_path / "task"
    save_json(task / "tests/fail_to_pass.json", [{"nodeid": "test_a"}])
    save_json(task / "tests/pass_to_pass.json", ["legacy"])
    calls = []

    def harbor(args, log):
        calls.append(args)
        if args[0] == "lint":
            return "[]"
        assert flag in args and "-y" in args
        mode = args[args.index("-a") + 1]
        verifier = Path(args[args.index("-o") + 1]) / "job/trial/verifier"
        save_json(verifier / "reward.json", {"reward": int(mode == "oracle")})
        save_json(verifier / "cases.json", {
            "feature": {"test_a": "passed" if mode == "oracle" else "assertion_failed"},
            "regression": {"legacy": "passed"}, "pytest_exit": int(mode == "nop"),
            "collection_errors": [], "unexpected_cases": [],
        })
        return ""

    monkeypatch.setattr(harbor_runner, "harbor_command", harbor)
    results = harbor_runner.validate_pair(task, scratch_path / "validation", cleanup=cleanup)
    assert [row["reward"] for row in results] == [0.0, 1.0]
    assert [args[0] for args in calls] == ["lint", "run", "run"]
    assert results[0]["counts"]["feature"] == {"passed": 0, "total": 1}


def test_legacy_generate_flags_still_work(monkeypatch):
    received = []

    def generate(root, axes, seed, temperature, **kwargs):
        received.append((axes, seed, temperature, kwargs))

    monkeypatch.setattr(cli, "generate", generate)
    assert cli.main(["--axis", "completion", "--seed", "8", "--temperature", ".3"]) == 0
    assert received == [(["completion"], 8, .3, {"count": None, "max_retries": 3})]


def test_pair_records_oracle_even_when_nop_rejects(scratch_path, monkeypatch):
    checked = []

    def run_gate(task, mode, output, *, cleanup):
        checked.append(mode)
        if mode == "nop":
            raise GateRejected("nop reward drift", mode="nop", reward=.5)
        return gate("oracle", 1, "passed")

    monkeypatch.setattr(harbor_runner, "run_gate", run_gate)
    with pytest.raises(GateRejected) as rejected:
        harbor_runner.validate_pair(scratch_path, scratch_path / "run", run_lint=False)
    assert checked == ["nop", "oracle"]
    assert rejected.value.details["observed"] == {"nop": .5, "oracle": 1}
    assert (scratch_path / "run/pair-failure.json").is_file()
    assert not (scratch_path / "run/gates.json").exists()



@pytest.mark.parametrize("error_type", ["ProviderConfigurationError", "ProviderRateLimitError"])
def test_provider_failure_records_one_rejection(scratch_path, monkeypatch, error_type):
    from factory import llm_client

    error = getattr(llm_client, error_type)

    def fail(*args):
        raise error("Groq rejected the request.")

    monkeypatch.setattr(cli, "generate_spec", fail)
    output = scratch_path / "evidence/runs/round/slot"
    with pytest.raises(error, match="Groq rejected"):
        cli.generate_one(scratch_path, scratch_path, "sha", {"axis": "completion"},
                         object(), output, max_retries=3)
    assert len(list((scratch_path / "rejected").rglob("rejection.json"))) == 1



@pytest.mark.parametrize("citation_valid", [True, False])
def test_spec_schema_enforces_citations_from_visible_context(citation_valid):
    from pydantic import ValidationError
    from factory.spec_generator import generate_spec

    spec = spec_fixture()
    source = spec.baseline_symbols[0]
    path, symbol = source.split("::")
    index = {
        "axis": spec.axis,
        "base_commit": "commit",
        "symbols": [{"path": path, "symbol": symbol, "summary": "Test runner.", "source": ""}],
        "existing_behaviors": [],
        "upstream_tests": [],
    }

    class Client:
        def ask(self, stage, system, payload, response_type):
            assert payload["allowed_baseline_symbols"] == (source,)
            fields = response_type.model_json_schema()["properties"]
            assert fields["axis"]["const"] == spec.axis
            assert fields["baseline_symbols"]["items"]["const"] == source
            result = spec.model_dump(exclude={"axis"})
            if not citation_valid:
                result["baseline_symbols"] = [symbol]
            return response_type.model_validate(result)

    if citation_valid:
        assert generate_spec(Client(), index) == spec
    else:
        with pytest.raises(ValidationError, match="baseline_symbols"):
            generate_spec(Client(), index)
