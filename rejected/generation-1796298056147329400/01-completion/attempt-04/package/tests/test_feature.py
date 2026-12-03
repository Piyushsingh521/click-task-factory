import click
import pytest
from click.shell_completion import CompletionItem, ShellComplete
from click.testing import CliRunner


class _CompletionHarness(ShellComplete):
    name = "test"
    source_template = ""

    def __init__(self, values):
        super().__init__(click.Command("demo"), {}, "demo")
        self.items = [CompletionItem(value) for value in values]

    def get_completion_args(self):
        return [], ""

    def get_completions(self, args, incomplete):
        return self.items

    def format_completion(self, item):
        return item.value


def test_max_completions_defaults_to_none():
    assert hasattr(ShellComplete, "max_completions")
    assert ShellComplete.max_completions is None


def test_complete_limits_output_without_changing_candidates():
    assert hasattr(ShellComplete, "max_completions")
    harness = _CompletionHarness(["zeta", "alpha", "zeta", "last"])
    harness.max_completions = 3

    assert harness.complete() == "zeta\nalpha\nzeta"
    assert [item.value for item in harness.get_completions([], "")] == [
        "zeta",
        "alpha",
        "zeta",
        "last",
    ]


def test_complete_returns_all_available_items_or_empty_string():
    assert hasattr(ShellComplete, "max_completions")
    harness = _CompletionHarness(["only"])
    harness.max_completions = 5
    assert harness.complete() == "only"

    empty = _CompletionHarness([])
    empty.max_completions = 1
    assert empty.complete() == ""


def test_invalid_max_completions_values_raise_value_error():
    assert hasattr(ShellComplete, "max_completions")
    for invalid in (True, False, 0, -1, "2", 2.5, [], object()):
        harness = _CompletionHarness(["candidate"])
        harness.max_completions = invalid
        with pytest.raises(ValueError):
            harness.complete()


def test_none_max_completions_keeps_unlimited_newline_joining():
    assert hasattr(ShellComplete, "max_completions")
    harness = _CompletionHarness(["first", "second", "third"])
    harness.max_completions = None
    assert harness.complete() == "first\nsecond\nthird"


def test_help_does_not_expose_max_completions():
    assert hasattr(ShellComplete, "max_completions")
    command = click.Command("demo", help="Demo command.")
    result = CliRunner().invoke(command, ["--help"], prog_name="demo")

    assert result.exit_code == 0
    assert "Demo command." in result.output
    assert "max_completions" not in result.output


def test_legacy_completion_output_is_newline_joined():
    harness = _CompletionHarness(["first", "second"])
    assert harness.complete() == "first\nsecond"
