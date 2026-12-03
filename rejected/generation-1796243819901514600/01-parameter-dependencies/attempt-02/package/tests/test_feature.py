import inspect

import click
import pytest
from click.testing import CliRunner


def test_option_required_when_command_line_trigger_is_supplied():
    assert "required_if" in inspect.signature(click.option).parameters
    called = []

    @click.command()
    @click.option("--dependent", required_if="trigger")
    @click.option("--trigger")
    def command(trigger, dependent):
        called.append((trigger, dependent))

    result = CliRunner().invoke(command, ["--trigger", "value"])
    assert result.exit_code == 2
    assert "Missing option '--dependent'." in result.output
    assert called == []


def test_argument_required_when_its_trigger_is_absent():
    assert "required_if" in inspect.signature(click.argument).parameters
    called = []

    @click.command()
    @click.argument("dependent", required_if="trigger")
    @click.argument("trigger", required=False)
    def command(dependent, trigger):
        called.append((dependent, trigger))

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 2
    assert "Missing argument 'DEPENDENT'." in result.output
    assert called == []


def test_default_source_does_not_activate_option_requirement():
    assert "required_if" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependent", default="dependent-default", required_if="trigger")
    @click.option("--trigger", default="ordinary-default")
    def command(trigger, dependent):
        click.echo(f"{trigger}:{dependent}")

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 0
    assert result.output.strip() == "ordinary-default:dependent-default"


def test_environment_source_activates_option_requirement():
    assert "required_if" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependent", required_if="trigger")
    @click.option("--trigger", envvar="TRIGGER")
    def command(trigger, dependent):
        click.echo("called")

    result = CliRunner().invoke(command, [], env={"TRIGGER": "from-env"})
    assert result.exit_code == 2
    assert "Missing option '--dependent'." in result.output


def test_default_map_source_activates_option_requirement():
    assert "required_if" in inspect.signature(click.option).parameters

    @click.command(context_settings={"default_map": {"trigger": "from-map"}})
    @click.option("--dependent", required_if="trigger")
    @click.option("--trigger")
    def command(trigger, dependent):
        click.echo("called")

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 2
    assert "Missing option '--dependent'." in result.output


def test_any_listed_trigger_activates_requirement_and_duplicates_are_harmless():
    assert "required_if" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependent", required_if=["alpha", "beta", "alpha"])
    @click.option("--alpha")
    @click.option("--beta")
    def command(dependent, alpha, beta):
        click.echo("called")

    result = CliRunner().invoke(command, ["--beta", "present"])
    assert result.exit_code == 2
    assert "Missing option '--dependent'." in result.output


def test_string_trigger_resolves_normalized_option_name():
    assert "required_if" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependent", required_if="source_value")
    @click.option("--source-value")
    def command(dependent, source_value):
        click.echo("called")

    result = CliRunner().invoke(command, ["--source-value", "present"])
    assert result.exit_code == 2
    assert "Missing option '--dependent'." in result.output


def test_invalid_required_if_types_raise_type_error():
    assert "required_if" in inspect.signature(click.option).parameters
    assert "required_if" in inspect.signature(click.argument).parameters

    with pytest.raises(TypeError):
        @click.command()
        @click.option("--dependent", required_if=1)
        def bad_option(dependent):
            pass

    with pytest.raises(TypeError):
        @click.command()
        @click.option("--dependent", required_if=["trigger", 1])
        @click.option("--trigger")
        def bad_option_sequence(dependent, trigger):
            pass

    with pytest.raises(TypeError):
        @click.command()
        @click.argument("dependent", required_if=["trigger", 1])
        @click.argument("trigger", required=False)
        def bad_argument_sequence(dependent, trigger):
            pass


def test_unknown_empty_and_self_trigger_names_raise_value_error():
    assert "required_if" in inspect.signature(click.option).parameters

    with pytest.raises(ValueError):
        @click.command()
        @click.option("--dependent", required_if="unknown")
        def unknown_command(dependent):
            pass

        unknown_command.make_context("unknown-command", [])

    with pytest.raises(ValueError):
        @click.command()
        @click.option("--dependent", required_if="")
        def empty_command(dependent):
            pass

        empty_command.make_context("empty-command", [])

    with pytest.raises(ValueError):
        @click.command()
        @click.option("--value", required_if="value")
        def self_command(value):
            pass

        self_command.make_context("self-command", [])


def test_conditional_option_help_matches_unconditional_help():
    plain_runner = CliRunner()

    @click.command()
    @click.option("--dependent")
    @click.option("--trigger")
    def plain(dependent, trigger):
        pass

    plain_result = plain_runner.invoke(plain, ["--help"])
    assert plain_result.exit_code == 0

    assert "required_if" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependent", required_if="trigger")
    @click.option("--trigger")
    def conditional(dependent, trigger):
        pass

    conditional_result = plain_runner.invoke(conditional, ["--help"])
    assert conditional_result.exit_code == 0
    assert conditional_result.output == plain_result.output


def test_conditional_requirement_uses_usage_error_exit_code_and_blocks_callback():
    assert "required_if" in inspect.signature(click.option).parameters
    called = []

    @click.command()
    @click.option("--dependent", required_if="trigger")
    @click.option("--trigger")
    def command(trigger, dependent):
        called.append(True)

    result = CliRunner().invoke(command, ["--trigger", "yes"])
    assert result.exit_code == 2
    assert called == []


def test_legacy_envvar_list_uses_first_nonempty_value():
    @click.command()
    @click.option("--value", envvar=["FIRST_VALUE", "SECOND_VALUE"])
    def command(value):
        click.echo(value)

    result = CliRunner().invoke(
        command,
        [],
        env={"FIRST_VALUE": "first", "SECOND_VALUE": "second"},
    )
    assert result.exit_code == 0
    assert result.output.strip() == "first"
