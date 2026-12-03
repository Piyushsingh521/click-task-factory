import inspect

import pytest
from click import Argument, Choice, Command
from click.shell_completion import ShellComplete
from click.testing import CliRunner


_VALUES = ["alpha", "beta", "gamma"]


def _make_completion_handler():
    command = Command(
        "cli", params=[Argument(["value"], type=Choice(_VALUES))]
    )
    return ShellComplete(command, {}, "cli", "_CLI_COMPLETE")


def test_get_completions_default_and_limited_results():
    parameters = inspect.signature(ShellComplete.get_completions).parameters
    assert "limit" in parameters
    assert parameters["limit"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parameters["limit"].default is None

    handler = _make_completion_handler()
    unlimited = handler.get_completions([], "")
    assert [item.value for item in unlimited] == _VALUES
    assert handler.get_completions([], "", limit=None) == unlimited
    assert handler.get_completions([], "", limit=2) == unlimited[:2]
    assert handler.get_completions([], "", limit=1) == unlimited[:1]
    assert handler.get_completions([], "", limit=0) == []


def test_get_completions_rejects_invalid_limits():
    assert "limit" in inspect.signature(ShellComplete.get_completions).parameters

    handler = _make_completion_handler()
    for invalid in (-1, -10):
        with pytest.raises(ValueError):
            handler.get_completions([], "", limit=invalid)

    for invalid in (True, False, "1", 1.5, [], object()):
        with pytest.raises(TypeError):
            handler.get_completions([], "", limit=invalid)


def test_completion_cli_remains_unlimited_and_help_has_no_limit_option():
    assert "limit" in inspect.signature(ShellComplete.get_completions).parameters

    command = Command(
        "cli", params=[Argument(["value"], type=Choice(_VALUES))]
    )
    runner = CliRunner()
    result = runner.invoke(
        command,
        env={
            "_CLI_COMPLETE": "bash_complete",
            "COMP_WORDS": "cli ",
            "COMP_CWORD": "1",
        },
        prog_name="cli",
    )
    assert result.exit_code == 0
    assert result.output.splitlines() == [
        "plain,alpha",
        "plain,beta",
        "plain,gamma",
    ]

    help_result = runner.invoke(command, ["--help"], prog_name="cli")
    assert help_result.exit_code == 0
    assert "limit" not in help_result.output

    unsupported = runner.invoke(
        command,
        env={"_CLI_COMPLETE": "unsupported_complete"},
        prog_name="cli",
    )
    assert unsupported.exit_code == 1


def test_legacy_completion_items_preserve_choice_order():
    handler = _make_completion_handler()
    assert [item.value for item in handler.get_completions([], "")] == _VALUES
