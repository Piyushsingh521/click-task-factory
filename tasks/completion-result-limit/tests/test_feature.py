import inspect

import click
import pytest
from click.shell_completion import CompletionItem, ShellComplete, add_completion_class
from click.testing import CliRunner


def _completion_values(items):
    return [(item.value, item.type) for item in items]


def _command_group():
    commands = {
        name: click.Command(name, callback=lambda: None)
        for name in ("alpha", "alpine", "beta")
    }
    return click.Group("root", commands=commands)


def test_default_completion_is_unlimited():
    assert hasattr(ShellComplete, "max_completions")

    class DefaultShell(ShellComplete):
        pass

    assert ShellComplete.max_completions is None
    assert DefaultShell.max_completions is None
    completer = DefaultShell(_command_group(), {}, "prog")
    items = completer.get_completions([], "")
    assert len(items) == 3
    assert [item.value for item in items] == ["alpha", "alpine", "beta"]


def test_command_completion_limit_preserves_order_and_items():
    assert hasattr(ShellComplete, "max_completions")

    class UnlimitedShell(ShellComplete):
        max_completions = None

    class LimitedShell(ShellComplete):
        max_completions = 2

    cli = _command_group()
    all_items = UnlimitedShell(cli, {}, "prog").get_completions([], "")
    limited_items = LimitedShell(cli, {}, "prog").get_completions([], "")

    assert len(limited_items) == 2
    assert _completion_values(limited_items) == _completion_values(all_items[:2])


def test_parameter_completion_obeys_the_same_limit():
    assert hasattr(ShellComplete, "max_completions")

    class UnlimitedShell(ShellComplete):
        max_completions = None

    class LimitedShell(ShellComplete):
        max_completions = 2

    cli = click.Command(
        "paint",
        params=[
            click.Argument(
                ["shade"], type=click.Choice(["amber", "azure", "black"])
            )
        ],
        callback=lambda shade: None,
    )
    all_items = UnlimitedShell(cli, {}, "prog").get_completions([], "")
    limited_items = LimitedShell(cli, {}, "prog").get_completions([], "")

    assert len(all_items) == 3
    assert len(limited_items) == 2
    assert _completion_values(limited_items) == _completion_values(all_items[:2])


def test_invalid_completion_limits_raise_value_error():
    assert hasattr(ShellComplete, "max_completions")

    cli = _command_group()
    for invalid_limit in (True, False, 0, -1, 1.5, "2"):
        InvalidShell = type(
            "InvalidShell",
            (ShellComplete,),
            {"max_completions": invalid_limit},
        )
        with pytest.raises(ValueError):
            InvalidShell(cli, {}, "prog").get_completions([], "")


def test_invalid_limit_cli_completion_has_no_output_and_exits_one():
    assert hasattr(ShellComplete, "max_completions")

    class InvalidCliShell(ShellComplete):
        max_completions = 0

        def get_completion_args(self):
            return [], ""

    add_completion_class(InvalidCliShell, "invalid_limit_test")
    result = CliRunner().invoke(
        _command_group(),
        [],
        prog_name="prog",
        env={"_PROG_COMPLETE": "invalid_limit_test_complete"},
    )

    assert result.exit_code == 1
    assert result.output == ""


def test_completion_signatures_and_callback_exceptions_are_unchanged():
    assert hasattr(ShellComplete, "max_completions")

    assert tuple(inspect.signature(ShellComplete.get_completions).parameters) == (
        "self",
        "args",
        "incomplete",
    )
    assert tuple(inspect.signature(ShellComplete.complete).parameters) == ("self",)

    def callback(ctx, param, incomplete):
        raise RuntimeError("callback failure")

    callback_cli = click.Command(
        "callback-command",
        params=[click.Argument(["value"], shell_complete=callback)],
        callback=lambda value: None,
    )
    with pytest.raises(RuntimeError, match="callback failure"):
        ShellComplete(callback_cli, {}, "prog").get_completions([], "x")

    class ExplodingType(click.ParamType):
        def shell_complete(self, ctx, param, incomplete):
            raise LookupError("parameter type failure")

    type_cli = click.Command(
        "type-command",
        params=[click.Argument(["value"], type=ExplodingType())],
        callback=lambda value: None,
    )
    with pytest.raises(LookupError, match="parameter type failure"):
        ShellComplete(type_cli, {}, "prog").get_completions([], "x")


def test_help_is_unchanged_by_completion_limit():
    assert hasattr(ShellComplete, "max_completions")

    class LimitedShell(ShellComplete):
        max_completions = 1

    cli = _command_group()
    runner = CliRunner()
    before = runner.invoke(cli, ["--help"], prog_name="prog")
    after = runner.invoke(cli, ["--help"], prog_name="prog")

    assert LimitedShell.max_completions == 1
    assert before.exit_code == 0
    assert after.exit_code == 0
    assert after.output == before.output


def test_legacy_completion_item_data():
    item = CompletionItem("entry", "plain", "description")

    assert item.value == "entry"
    assert item.type == "plain"
    assert item.help == "description"
