import inspect

import click
from click.testing import CliRunner


def test_join_sequence_values_in_order_and_keep_whitespace():
    assert "envvar_joiner" in inspect.signature(click.Option.__init__).parameters

    def callback(value):
        click.echo(value)

    command = click.command()(click.option(
        "--value", envvar=("JOIN_A", "JOIN_B", "JOIN_C", "JOIN_D"), envvar_joiner="|"
    )(callback))
    result = CliRunner().invoke(
        command,
        [],
        env={"JOIN_A": "alpha", "JOIN_B": "", "JOIN_C": " ", "JOIN_D": "omega"},
    )

    assert result.exit_code == 0
    assert result.output == "alpha|| |omega\n"


def test_join_empty_values_resolves_to_default():
    assert "envvar_joiner" in inspect.signature(click.Option.__init__).parameters

    def callback(value):
        click.echo(value)

    command = click.command()(click.option(
        "--value", envvar=("JOIN_EMPTY_A", "JOIN_EMPTY_B"), envvar_joiner=",", default="fallback"
    )(callback))
    result = CliRunner().invoke(
        command, [], env={"JOIN_EMPTY_A": "", "JOIN_EMPTY_B": ""}
    )

    assert result.exit_code == 0
    assert result.output == "fallback\n"


def test_parameter_constructor_accepts_envvar_joiner():
    assert "envvar_joiner" in inspect.signature(click.Parameter.__init__).parameters

    parameter = click.Parameter("value", envvar_joiner="::")

    assert parameter.envvar_joiner == "::"


def test_single_envvar_is_unchanged_by_joiner():
    assert "envvar_joiner" in inspect.signature(click.Option.__init__).parameters

    def callback(value):
        click.echo(value)

    command = click.command()(click.option(
        "--value", envvar="JOIN_SINGLE", envvar_joiner="|"
    )(callback))
    result = CliRunner().invoke(command, [], env={"JOIN_SINGLE": "one two"})

    assert result.exit_code == 0
    assert result.output == "one two\n"


def test_joined_environment_value_still_uses_type_conversion():
    assert "envvar_joiner" in inspect.signature(click.Option.__init__).parameters

    def callback(value):
        click.echo(value)

    command = click.command()(click.option(
        "--value", type=int, envvar=("JOIN_INT_A", "JOIN_INT_B"), envvar_joiner="-"
    )(callback))
    result = CliRunner().invoke(
        command, [], env={"JOIN_INT_A": "12", "JOIN_INT_B": "not-an-int"}
    )

    assert result.exit_code == 2
    assert "Invalid value" in result.output


def test_invalid_envvar_joiner_is_rejected_by_constructors():
    assert "envvar_joiner" in inspect.signature(click.Parameter.__init__).parameters
    assert "envvar_joiner" in inspect.signature(click.Option.__init__).parameters

    try:
        click.Parameter("value", envvar_joiner=7)
    except TypeError:
        parameter_rejected = True
    else:
        parameter_rejected = False

    try:
        click.Option(["--value"], envvar_joiner=7)
    except TypeError:
        option_rejected = True
    else:
        option_rejected = False

    assert parameter_rejected
    assert option_rejected


def test_joiner_is_accepted_by_option_decorator_and_hidden_from_help():
    assert "envvar_joiner" in inspect.signature(click.Option.__init__).parameters

    def callback(value):
        click.echo(value)

    command = click.command()(click.option(
        "--value", envvar=("JOIN_HELP_A", "JOIN_HELP_B"), envvar_joiner="+"
    )(callback))
    result = CliRunner().invoke(command, ["--help"])

    assert result.exit_code == 0
    assert "envvar_joiner" not in result.output


def test_default_sequence_envvar_uses_first_nonempty():
    def callback(value):
        click.echo(value)

    command = click.command()(click.option(
        "--value", envvar=("LEGACY_EMPTY", "LEGACY_FIRST", "LEGACY_NEXT")
    )(callback))
    result = CliRunner().invoke(
        command,
        [],
        env={"LEGACY_EMPTY": "", "LEGACY_FIRST": "first", "LEGACY_NEXT": "next"},
    )

    assert result.exit_code == 0
    assert result.output == "first\n"
