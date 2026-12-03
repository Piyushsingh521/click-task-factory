import inspect

import click
import pytest
from click.testing import CliRunner


def test_option_requires_is_stored_as_a_tuple():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", requires=["secondary"])
    @click.option("--secondary")
    def command(primary, secondary):
        pass

    primary = next(param for param in command.params if param.name == "primary")
    assert primary.requires == ("secondary",)
    assert isinstance(primary.requires, tuple)


def test_option_requires_defaults_to_an_empty_tuple():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    option = click.Option(["--plain"])
    assert option.requires == ()
    assert isinstance(option.requires, tuple)


def test_argument_requires_is_supported():
    assert "requires" in inspect.signature(click.Argument.__init__).parameters

    @click.command()
    @click.argument("primary", required=False, requires=["secondary"])
    @click.argument("secondary", required=False)
    def command(primary, secondary):
        pass

    primary = next(param for param in command.params if param.name == "primary")
    assert primary.requires == ("secondary",)
    assert isinstance(primary.requires, tuple)


def test_invalid_option_requires_names_are_rejected():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    for requires in ("other", [""], ["other", "other"], ["foo_bar"]):
        with pytest.raises(ValueError):
            click.Option(["--foo-bar"], requires=requires)


def test_unknown_option_dependency_is_rejected_when_command_is_built():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    params = [click.Option(["--primary"], requires=["missing"])]
    with pytest.raises(ValueError):
        click.Command("command", params=params, callback=lambda **kwargs: None)


def test_ambiguous_option_dependency_is_rejected_when_command_is_built():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    params = [
        click.Option(["--first-target"], name="target"),
        click.Option(["--second-target"], name="target"),
        click.Option(["--dependent"], requires=["target"]),
    ]
    with pytest.raises(ValueError):
        click.Command("command", params=params, callback=lambda **kwargs: None)


def test_option_dependency_requires_explicit_command_line_presence():
    assert "requires" in inspect.signature(click.Option.__init__).parameters
    called = []

    @click.command()
    @click.option("--primary", requires=["secondary"])
    @click.option("--secondary")
    def command(primary, secondary):
        called.append((primary, secondary))

    result = CliRunner().invoke(command, ["--primary", "one"])
    assert result.exit_code == 2
    assert "Missing required parameter 'secondary' for 'primary'." in result.output
    assert called == []


def test_default_source_does_not_activate_option_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", default="from-default", requires=["secondary"])
    @click.option("--secondary")
    def command(primary, secondary):
        click.echo(primary)

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 0
    assert result.output == "from-default\n"


def test_default_map_source_activates_option_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(context_settings={"default_map": {"primary": "from-map"}})
    @click.option("--primary", requires=["secondary"])
    @click.option("--secondary")
    def command(primary, secondary):
        pass

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 2
    assert "Missing required parameter 'secondary' for 'primary'." in result.output


def test_environment_source_activates_option_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", envvar="PRIMARY_VALUE", requires=["secondary"])
    @click.option("--secondary")
    def command(primary, secondary):
        pass

    result = CliRunner().invoke(command, [], env={"PRIMARY_VALUE": "from-env"})
    assert result.exit_code == 2
    assert "Missing required parameter 'secondary' for 'primary'." in result.output


def test_explicit_empty_string_activates_option_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", requires=["secondary"])
    @click.option("--secondary")
    def command(primary, secondary):
        pass

    result = CliRunner().invoke(command, ["--primary", ""])
    assert result.exit_code == 2
    assert "Missing required parameter 'secondary' for 'primary'." in result.output


def test_explicit_false_flag_activates_option_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--enabled", is_flag=True, requires=["secondary"])
    @click.option("--secondary")
    def command(enabled, secondary):
        pass

    result = CliRunner().invoke(command, ["--enabled"])
    assert result.exit_code == 2
    assert "Missing required parameter 'secondary' for 'enabled'." in result.output


def test_argument_dependency_is_checked_when_argument_is_explicit():
    assert "requires" in inspect.signature(click.Argument.__init__).parameters

    @click.command()
    @click.argument("primary", required=False, requires=["secondary"])
    @click.argument("secondary", required=False)
    def command(primary, secondary):
        pass

    result = CliRunner().invoke(command, ["value"])
    assert result.exit_code == 2
    assert "Missing required parameter 'secondary' for 'primary'." in result.output


def test_expose_value_false_parameter_can_satisfy_a_dependency():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", requires=["token"])
    @click.option("--token", expose_value=False)
    def command(primary):
        click.echo(primary)

    result = CliRunner().invoke(command, ["--primary", "value", "--token", "secret"])
    assert result.exit_code == 0
    assert result.output == "value\n"


def test_dependency_validation_uses_command_parameter_order():
    assert "requires" in inspect.signature(click.Option.__init__).parameters
    params = [
        click.Option(["--first"], requires=["missing_first"]),
        click.Option(["--second"], requires=["missing_second"]),
    ]
    command = click.Command("command", params=params, callback=lambda **kwargs: None)
    ctx = command.make_context("command", ["--first", "1", "--second", "2"])
    try:
        with pytest.raises(click.MissingParameter) as exc_info:
            command.invoke(ctx)
        assert exc_info.value.message == "Missing required parameter 'missing_first' for 'first'."
        assert exc_info.value.param.name == "missing_first"
    finally:
        ctx.close()


def test_dependency_validation_uses_declaration_order():
    assert "requires" in inspect.signature(click.Option.__init__).parameters
    params = [click.Option(["--primary"], requires=["second", "first"])]
    command = click.Command("command", params=params, callback=lambda **kwargs: None)
    ctx = command.make_context("command", ["--primary", "value"])
    try:
        with pytest.raises(click.MissingParameter) as exc_info:
            command.invoke(ctx)
        assert exc_info.value.message == "Missing required parameter 'second' for 'primary'."
        assert exc_info.value.param.name == "second"
    finally:
        ctx.close()


def test_prompt_source_activates_option_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", prompt=True, requires=["secondary"])
    @click.option("--secondary")
    def command(primary, secondary):
        pass

    result = CliRunner().invoke(command, [], input="from-prompt\n")
    assert result.exit_code == 2
    assert "Missing required parameter 'secondary' for 'primary'." in result.output


def test_dependency_cycles_are_allowed_when_all_parameters_are_supplied():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--first", requires=["second"])
    @click.option("--second", requires=["first"])
    def command(first, second):
        click.echo(f"{first}:{second}")

    result = CliRunner().invoke(command, ["--first", "a", "--second", "b"])
    assert result.exit_code == 0
    assert result.output == "a:b\n"


def test_help_bypasses_dependencies_without_changing_help_output():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary")
    @click.option("--secondary")
    def without_dependencies(primary, secondary):
        pass

    @click.command()
    @click.option("--primary", requires=["secondary"])
    @click.option("--secondary")
    def with_dependencies(primary, secondary):
        pass

    runner = CliRunner()
    plain = runner.invoke(without_dependencies, ["--help"], prog_name="tool")
    dependent = runner.invoke(with_dependencies, ["--help"], prog_name="tool")
    assert plain.exit_code == 0
    assert dependent.exit_code == 0
    assert dependent.output == plain.output


def test_legacy_parameters_without_dependencies_keep_existing_behavior():
    @click.command()
    @click.option("--value", default="fallback")
    def command(value):
        click.echo(value)

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 0
    assert result.output == "fallback\n"
