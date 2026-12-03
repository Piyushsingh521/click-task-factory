from click import Command
from click.shell_completion import CompletionItem, ShellComplete
from click.testing import CliRunner


def _make_completer(items):
    class TestShellComplete(ShellComplete):
        def get_completion_args(self):
            return [], ""

        def get_completions(self, args, incomplete):
            return items

        def format_completion(self, item):
            return item.value

    return TestShellComplete(Command("cmd"), {}, "cmd", "_CMD_COMPLETE")


def test_legacy_completion_output_is_newline_joined():
    completer = _make_completer(
        [CompletionItem("first"), CompletionItem("second")]
    )

    assert completer.complete() == "first\nsecond"


def test_max_completions_defaults_to_none():
    assert hasattr(ShellComplete, "max_completions")
    assert ShellComplete.max_completions is None


def test_complete_limits_output_without_changing_candidates():
    assert hasattr(ShellComplete, "max_completions")
    items = [CompletionItem("z"), CompletionItem("a"), CompletionItem("z")]
    completer = _make_completer(items)
    completer.max_completions = 2

    assert [item.value for item in completer.get_completions([], "")] == [
        "z",
        "a",
        "z",
    ]
    assert completer.complete() == "z\na"


def test_complete_returns_all_available_items_or_empty_string():
    assert hasattr(ShellComplete, "max_completions")
    completer = _make_completer([CompletionItem("only")])
    completer.max_completions = 3
    assert completer.complete() == "only"

    empty_completer = _make_completer([])
    empty_completer.max_completions = 1
    assert empty_completer.complete() == ""


def test_invalid_max_completions_values_raise_value_error():
    assert hasattr(ShellComplete, "max_completions")

    for invalid_value in (True, False, 0, -1, "2", 1.5):
        completer = _make_completer([CompletionItem("item")])
        completer.max_completions = invalid_value
        try:
            completer.complete()
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {invalid_value!r}")


def test_none_max_completions_keeps_unlimited_newline_joining():
    assert hasattr(ShellComplete, "max_completions")
    completer = _make_completer(
        [CompletionItem("first"), CompletionItem("second")]
    )
    completer.max_completions = None

    assert completer.complete() == "first\nsecond"


def test_help_does_not_expose_max_completions():
    assert hasattr(ShellComplete, "max_completions")
    result = CliRunner().invoke(Command("cmd"), ["--help"], prog_name="cmd")

    assert result.exit_code == 0
    assert "max-completions" not in result.output
    assert "max_completions" not in result.output
