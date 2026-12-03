import pytest
from click import Command
from click.shell_completion import (
    CompletionItem,
    ShellComplete,
    add_completion_class,
    shell_complete,
)
from click.testing import CliRunner


def _make_completion_runner(items, limit):
    class CompletionRunner(ShellComplete):
        max_completions = limit

        def get_completion_args(self):
            return [], ""

        def get_completions(self, args, incomplete):
            return list(items)

        def format_completion(self, item):
            return item.value

    return CompletionRunner(Command("cmd"), {}, "cmd", "_CMD_COMPLETE")


def test_default_limit_is_none_and_completion_is_uncapped():
    assert hasattr(ShellComplete, "max_completions")
    assert ShellComplete.max_completions is None

    items = [CompletionItem("first"), CompletionItem("second"), CompletionItem("first")]
    runner = _make_completion_runner(items, None)

    assert runner.get_completions([], "") == items
    assert runner.complete() == "first\nsecond\nfirst"


def test_positive_limit_keeps_first_items_in_order_without_deduplicating():
    assert hasattr(ShellComplete, "max_completions")

    items = [
        CompletionItem("repeat"),
        CompletionItem("middle"),
        CompletionItem("repeat"),
        CompletionItem("last"),
    ]
    runner = _make_completion_runner(items, 3)

    assert runner.complete() == "repeat\nmiddle\nrepeat"


def test_limit_above_candidate_count_and_empty_candidates():
    assert hasattr(ShellComplete, "max_completions")

    fewer = _make_completion_runner([CompletionItem("only")], 5)
    empty = _make_completion_runner([], 2)

    assert fewer.complete() == "only"
    assert empty.complete() == ""


def test_invalid_limits_raise_value_error():
    assert hasattr(ShellComplete, "max_completions")

    for invalid_limit in (True, False, 0, -1, "2", 1.5, object()):
        runner = _make_completion_runner([CompletionItem("candidate")], invalid_limit)
        with pytest.raises(ValueError):
            runner.complete()


def test_capped_complete_does_not_truncate_get_completions():
    assert hasattr(ShellComplete, "max_completions")

    items = [CompletionItem("one"), CompletionItem("two"), CompletionItem("three")]
    runner = _make_completion_runner(items, 1)

    assert [item.value for item in runner.get_completions([], "")] == ["one", "two", "three"]
    assert runner.complete() == "one"


def test_shell_completion_instruction_return_codes_and_invalid_configuration():
    assert hasattr(ShellComplete, "max_completions")

    class ValidCompletion(ShellComplete):
        max_completions = 1

        def get_completion_args(self):
            return [], ""

        def get_completions(self, args, incomplete):
            return [CompletionItem("first"), CompletionItem("second")]

        def format_completion(self, item):
            return item.value

    class InvalidCompletion(ShellComplete):
        max_completions = 0

        def get_completion_args(self):
            return [], ""

        def get_completions(self, args, incomplete):
            return [CompletionItem("candidate")]

        def format_completion(self, item):
            return item.value

    add_completion_class(ValidCompletion, name="limitcase")
    add_completion_class(InvalidCompletion, name="limitinvalid")

    assert shell_complete(Command("cmd"), {}, "cmd", "_CMD_COMPLETE", "unknown_complete") == 1
    assert shell_complete(Command("cmd"), {}, "cmd", "_CMD_COMPLETE", "limitcase_complete") == 0
    with pytest.raises(ValueError):
        shell_complete(Command("cmd"), {}, "cmd", "_CMD_COMPLETE", "limitinvalid_complete")


def test_help_output_is_unchanged_by_completion_limit_configuration():
    assert hasattr(ShellComplete, "max_completions")

    command = Command("hello", callback=lambda: None)
    runner = CliRunner()
    before = runner.invoke(command, ["--help"], prog_name="hello").output

    class ConfiguredCompletion(ShellComplete):
        max_completions = 2

    after = runner.invoke(command, ["--help"], prog_name="hello").output

    assert ConfiguredCompletion.max_completions == 2
    assert after == before
    assert "max-completions" not in after


def test_legacy_completion_item_value():
    item = CompletionItem("candidate")

    assert item.value == "candidate"
