"""Run the locked manifests inside the separate Harbor verifier image."""

import json
import os
from pathlib import Path

os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"

import pytest

APP = Path("/app")
TESTS = Path("/tests")
LOGS = Path("/logs/verifier")
CANDIDATE = APP / "src" / "click"


class CaseRecorder:
    def __init__(self):
        self.reports = {}
        self.collection_errors = []
        self.exception_types = {}

    def pytest_collectreport(self, report):
        if report.failed or report.skipped:
            self.collection_errors.append(report.nodeid)

    @pytest.hookimpl(wrapper=True)
    def pytest_runtest_makereport(self, item, call):
        report = yield
        nodeid = item.nodeid
        if nodeid.startswith("::") or "test_feature.py::" in nodeid:
            nodeid = str(TESTS / "test_feature.py") + "::" + nodeid.split("::", 1)[1]
        outcome = report.outcome
        if getattr(report, "wasxfail", None):
            outcome = "xfail"
        elif report.failed:
            if call.excinfo is not None:
                self.exception_types.setdefault(nodeid, {})[report.when] = call.excinfo.type.__name__
            outcome = ("assertion_failed" if call.when == "call" and call.excinfo is not None
                       and (call.excinfo.errisinstance(AssertionError)
                            or call.excinfo.type.__name__ == "Failed") else "error")
        self.reports.setdefault(nodeid, {})[report.when] = outcome
        return report

    def _single_result(self, nodeid):
        phases = self.reports.get(nodeid, {})
        if phases.get("setup") != "passed" or phases.get("teardown") != "passed":
            return "error"
        return phases.get("call", "error")

    def result(self, nodeid):
        if nodeid in self.reports:
            return self._single_result(nodeid)
        prefix = nodeid + "["
        matching = [key for key in self.reports if key.startswith(prefix)]
        if not matching:
            return "error"
        outcomes = [self._single_result(key) for key in matching]
        if all(outcome == "passed" for outcome in outcomes):
            return "passed"
        if "error" in outcomes:
            return "error"
        if "assertion_failed" in outcomes:
            return "assertion_failed"
        return outcomes[0]


def verify_candidate():
    # A separate verifier receives artifacts at the original agent-side path.
    # Its own image has no Click source there, so an absent artifact fails closed.
    if (not (CANDIDATE / "__init__.py").is_file()
            or CANDIDATE.is_symlink()
            or any(p.is_symlink() or not (p.is_file() or p.is_dir()) for p in CANDIDATE.rglob("*"))):
        raise ValueError("Candidate source artifact is absent or invalid")


def main():
    for filename in ("reward.txt", "reward.json", "cases.json"):
        (LOGS / filename).unlink(missing_ok=True)
    verify_candidate()
    feature = [row["nodeid"] for row in json.loads((TESTS / "fail_to_pass.json").read_bytes())]
    regression = json.loads((TESTS / "pass_to_pass.json").read_bytes())
    if not feature or not regression or len(set(feature + regression)) != len(feature + regression):
        raise ValueError("Invalid verifier manifests")
    os.chdir(APP)
    recorder = CaseRecorder()
    status = int(pytest.main(["-c", str(APP / "pyproject.toml"), "--tb=short", *regression, *feature],
                             plugins=[recorder]))
    categories = {
        "feature": {nodeid: recorder.result(nodeid) for nodeid in feature},
        "regression": {nodeid: recorder.result(nodeid) for nodeid in regression},
    }
    expected_set = set(feature + regression)
    report = {
        **categories, "pytest_exit": status, "collection_errors": recorder.collection_errors,
        "exception_types": recorder.exception_types,
        "unexpected_cases": sorted(
            key for key in recorder.reports
            if key not in expected_set and key.split("[", 1)[0] not in expected_set
        ),
    }
    (LOGS / "cases.json").write_text(json.dumps(report), encoding="utf-8")
    regressions_pass = all(result == "passed" for result in categories["regression"].values())
    reward = (sum(result == "passed" for result in categories["feature"].values()) / len(feature)
              if regressions_pass else 0.0)
    if status not in (0, 1) or report["collection_errors"] or report["unexpected_cases"]:
        return 2
    (LOGS / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    (LOGS / "reward.json").write_text(json.dumps({"reward": reward}) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
