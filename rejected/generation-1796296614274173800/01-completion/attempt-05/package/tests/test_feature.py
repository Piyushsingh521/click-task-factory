import click
import pytest
from click.shell_completion import CompletionItem
from click.testing import CliRunner


def test_custom_callback_none_falls_back_to_type_and_lists_are_authoritative():
    ctx = click.Context(click.Command("tool"))
    type_calls = []
    callback_calls = []
    type_items = [CompletionItem("from-type")]

    class RecordingType(click.ParamType):
        name = "recording"

        def shell_complete(self, ctx_arg, param, incomplete):
            type_calls.append((ctx_arg, param, incomplete))
            return type_items

    param_without_callback = click.Option(["--item"], type=RecordingType())
    assert [item.value for item in param_without_callback.shell_complete(ctx, "pre")] == ["from-type"]
    assert type_calls == [(ctx, param_without_callback, "pre")]

    type_calls.clear()

    def defer(ctx_arg, param, incomplete):
        callback_calls.append((ctx_arg, param, incomplete))
        return None

    param = click.Option(["--item"], type=RecordingType(), shell_complete=defer)
    result = param.shell_complete(ctx, "pre")
    assert result is type_items
    assert callback_calls == [(ctx, param, "pre")]
    assert type_calls == [(ctx, param, "pre")]

    type_calls.clear()
    empty_calls = []

    def return_empty(ctx_arg, param_arg, incomplete):
        empty_calls.append((ctx_arg, param_arg, incomplete))
        return []

    empty_param = click.Option(["--item"], type=RecordingType(), shell_complete=return_empty)
    assert empty_param.shell_complete(ctx, "pre") == []
    assert empty_calls == [(ctx, empty_param, "pre")]
    assert type_calls == []

    supplied_items = [CompletionItem("custom")]
    supplied_calls = []

    def return_candidates(ctx_arg, param_arg, incomplete):
        supplied_calls.append((ctx_arg, param_arg, incomplete))
        return supplied_items

    supplied_param = click.Option(["--item"], type=RecordingType(), shell_complete=return_candidates)
    assert supplied_param.shell_complete(ctx, "pre") is supplied_items
    assert supplied_calls == [(ctx, supplied_param, "pre")]
    assert type_calls == []


def test_completion_exceptions_propagate_unchanged_and_only_once():
    ctx = click.Context(click.Command("tool"))
    callback_error = RuntimeError("callback failed")
    callback_calls = []
    type_calls = []

    class RecordingType(click.ParamType):
        name = "recording"

        def shell_complete(self, ctx_arg, param, incomplete):
            type_calls.append((ctx_arg, param, incomplete))
            return []

    def raise_from_callback(ctx_arg, param, incomplete):
        callback_calls.append((ctx_arg, param, incomplete))
        raise callback_error

    callback_param = click.Option(
        ["--item"], type=RecordingType(), shell_complete=raise_from_callback
    )
    with pytest.raises(RuntimeError) as callback_exc:
        callback_param.shell_complete(ctx, "x")
    assert callback_exc.value is callback_error
    assert callback_calls == [(ctx, callback_param, "x")]
    assert type_calls == []

    type_error = ValueError("type failed")

    class RaisingType(click.ParamType):
        name = "raising"

        def shell_complete(self, ctx_arg, param, incomplete):
            type_calls.append((ctx_arg, param, incomplete))
            raise type_error

    fallback_calls = []

    def defer(ctx_arg, param, incomplete):
        fallback_calls.append((ctx_arg, param, incomplete))
        return None

    fallback_param = click.Option(
        ["--item"], type=RaisingType(), shell_complete=defer
    )
    with pytest.raises(ValueError) as type_exc:
        fallback_param.shell_complete(ctx, "x")
    assert type_exc.value is type_error
    assert fallback_calls == [(ctx, fallback_param, "x")]
    assert type_calls == [(ctx, fallback_param, "x")]


def test_cli_completion_falls_back_and_help_is_unchanged():
    runner = CliRunner()

    def defer(ctx, param, incomplete):
        return None

    completion_command = click.Command(
        "tool",
        params=[
            click.Option(
                ["--item"],
                type=click.Choice(["alpha", "beta"]),
                shell_complete=defer,
            )
        ],
        callback=lambda **kwargs: None,
    )
    completion = runner.invoke(
        completion_command,
        [],
        prog_name="tool",
        env={
            "_TOOL_COMPLETE": "bash_complete",
            "COMP_WORDS": "tool --item a",
            "COMP_CWORD": "2",
        },
    )
    assert completion.exit_code == 0
    assert completion.output.strip() == "plain,alpha"

    control_command = click.Command(
        "tool",
        params=[click.Option(["--item"], type=click.Choice(["alpha", "beta"]))],
        callback=lambda **kwargs: None,
    )
    help_with_callback = runner.invoke(completion_command, ["--help"], prog_name="tool")
    help_without_callback = runner.invoke(control_command, ["--help"], prog_name="tool")
    assert help_with_callback.exit_code == 0
    assert help_without_callback.exit_code == 0
    assert help_with_callback.output == help_without_callback.output


def test_legacy_choice_type_completion_without_custom_callback():
    ctx = click.Context(click.Command("tool"))
    param = click.Option(["--item"], type=click.Choice(["alpha", "beta"]))
    items = param.shell_complete(ctx, "a")
    assert [item.value for item in items] == ["alpha"]
