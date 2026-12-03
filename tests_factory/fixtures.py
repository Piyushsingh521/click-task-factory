from factory.spec_generator import TaskSpec
from factory.test_generator import TestBundle

BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def spec_fixture():
    return TaskSpec.model_validate({
        "slug": "packaging-fixture", "axis": "testing-sessions", "title": "Packaging fixture",
        "objective": "Inspect the static Harbor task layout.",
        "api": [{
            "owner": "fixture", "member": "entrypoint", "signature": "entrypoint() -> None",
            "types": "No arguments.", "defaults": "No defaults.", "exceptions": "Not applicable.",
            "exit_codes": "Not applicable.", "help_behavior": "Unchanged.",
        }],
        "requirements": [{"id": "REQ-1", "behavior": "Include an instruction."},
                         {"id": "REQ-2", "behavior": "Include locked metadata."}],
        "baseline_symbols": ["src/click/testing.py::CliRunner"],
    })


def bundle_fixture():
    return TestBundle.model_validate({
        "feature_source": "from click.testing import CliRunner\n\n# Static package fixture only.\n",
        "fail_to_pass": [
            {"nodeid": "/tests/test_feature.py::test_one", "requirements": ["REQ-1"]},
            {"nodeid": "/tests/test_feature.py::test_two", "requirements": ["REQ-2"]},
        ],
        "pass_to_pass": ["tests/test_testing.py::test_runner",
                         "/tests/test_feature.py::test_legacy"],
    })
