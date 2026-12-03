import pytest

from factory.harbor_runner import GateRejected, enforce_gate, parse_reward


def evidence(*feature, regression="passed", collection_errors=None):
    return {
        "feature": dict(zip(("one", "two"), feature, strict=True)),
        "regression": {"legacy": regression},
        "pytest_exit": int(any(value != "passed" for value in (*feature, regression))),
        "collection_errors": collection_errors or [],
        "unexpected_cases": [],
    }


@pytest.mark.parametrize(("mode", "reward", "feature"), [
    ("nop", 0.0, ("assertion_failed", "assertion_failed")),
    ("oracle", 1.0, ("passed", "passed")),
    ("mutant", 0.5, ("assertion_failed", "passed")),
])
def test_valid_gates(mode, reward, feature):
    enforce_gate(mode, reward, evidence(*feature), {"one", "two"}, {"legacy"})


@pytest.mark.parametrize(("mode", "reward", "report"), [
    ("nop", 0.0, evidence("error", "assertion_failed")),
    ("nop", 0.0, evidence("assertion_failed", "assertion_failed", regression="assertion_failed")),
    ("nop", 0.0, evidence("assertion_failed", "assertion_failed", collection_errors=["module"])),
    ("nop", 0.5, evidence("passed", "assertion_failed")),
    ("oracle", 0.5, evidence("passed", "assertion_failed")),
    ("oracle", 1.0, evidence("passed", "skipped")),
    ("oracle", 1.0, evidence("passed", "passed", regression="error")),
    ("mutant", 1.0, evidence("passed", "passed")),
    ("mutant", 0.0, evidence("error", "error")),
    ("mutant", 0.5, {**evidence("passed", "assertion_failed"), "unexpected_cases": ["stray"]}),
    ("nop", None, evidence("assertion_failed", "assertion_failed")),
    ("nop", 0.0, {**evidence("assertion_failed", "assertion_failed"), "feature": {}}),
])
def test_rejects_invalid_gates(mode, reward, report):
    with pytest.raises(GateRejected):
        enforce_gate(mode, reward, report, {"one", "two"}, {"legacy"})


@pytest.mark.parametrize(("text", "json_data", "expected"), [
    ("1.0\n", None, 1.0), (None, '{"reward": 0.25}', 0.25),
    ("0.0\n", '{"reward": 0}', 0.0),
])
def test_parse_valid_rewards(scratch_path, text, json_data, expected):
    if text is not None:
        (scratch_path / "reward.txt").write_text(text)
    if json_data is not None:
        (scratch_path / "reward.json").write_text(json_data)
    assert parse_reward(scratch_path) == expected


@pytest.mark.parametrize(("text", "json_data"), [
    (None, None), ("junk", None), ("nan", None), ("1.5", None),
    (None, '{"reward": null}'), (None, '{"reward": true}'),
    (None, '{"reward": "0"}'), ("0", '{"reward": 1}'), (None, "[]"),
])
def test_rejects_invalid_rewards(scratch_path, text, json_data):
    if text is not None:
        (scratch_path / "reward.txt").write_text(text)
    if json_data is not None:
        (scratch_path / "reward.json").write_text(json_data)
    with pytest.raises(GateRejected):
        parse_reward(scratch_path)
