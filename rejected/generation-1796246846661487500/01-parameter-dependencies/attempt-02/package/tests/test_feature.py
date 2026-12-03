import inspect

import click
from click.testing import CliRunner


def test_option_requirement_reports_usage_error():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--region")
    @click.option("--feature", requires="region")
    def command(feature, region):
        click.echo(feature)

    result = CliRunner().invoke(command, ["--feature", "maps"])
    assert result.exit_code == 2
    assert "Error: Parameter 'region' is required when 'feature' is provided." in result.output


def test_option_requirement_direct_invoke_raises_missing_parameter():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--region")
    @click.option("--feature", requires="region")
    def command(feature, region):
        return feature

    try:
        command.main(["--feature", "maps"], standalone_mode=False)
    except click.MissingParameter as exc:
        assert exc.param.name == "region"
        assert str(exc) == "Parameter 'region' is required when 'feature' is provided."
    else:
        assert False, "expected a MissingParameter for region"


def test_command_line_dependency_value_satisfies_requirement():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--region")
    @click.option("--feature", requires="region")
    def command(feature, region):
        click.echo(f"{feature}:{region}")

    result = CliRunner().invoke(command, ["--feature", "maps", "--region", "west"])
    assert result.exit_code == 0
    assert result.output == "maps:west\n"


def test_environment_variable_dependency_value_satisfies_requirement():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--region", envvar="REGION")
    @click.option("--feature", requires="region")
    def command(feature, region):
        click.echo(region)

    result = CliRunner().invoke(command, ["--feature", "maps"], env={"REGION": "east"})
    assert result.exit_code == 0
    assert result.output == "east\n"


def test_default_map_dependency_value_satisfies_requirement():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command(context_settings={"default_map": {"region": "south"}})
    @click.option("--region")
    @click.option("--feature", requires="region")
    def command(feature, region):
        click.echo(region)

    result = CliRunner().invoke(command, ["--feature", "maps"])
    assert result.exit_code == 0
    assert result.output == "south\n"


def test_prompt_dependency_value_satisfies_requirement():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--region", prompt=True)
    @click.option("--feature", requires="region")
    def command(feature, region):
        click.echo(region)

    result = CliRunner().invoke(command, ["--feature", "maps"], input="north\n")
    assert result.exit_code == 0
    assert "north" in result.output


def test_ordinary_default_does_not_satisfy_dependency():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--region", default="north")
    @click.option("--feature", requires="region")
    def command(feature, region):
        click.echo(feature)

    result = CliRunner().invoke(command, ["--feature", "maps"])
    assert result.exit_code == 2
    assert "Error: Parameter 'region' is required when 'feature' is provided." in result.output


def test_ordinary_default_dependent_does_not_activate_requirement():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--region")
    @click.option("--feature", default="maps", requires="region")
    def command(feature, region):
        click.echo(feature)

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 0
    assert result.output == "maps\n"


def test_dependencies_are_checked_in_declared_order():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--first")
    @click.option("--second")
    @click.option("--feature", requires=("first", "second"))
    def command(feature, first, second):
        click.echo(feature)

    result = CliRunner().invoke(command, ["--feature", "maps"])
    assert result.exit_code == 2
    assert "Error: Parameter 'first' is required when 'feature' is provided." in result.output
    assert "Parameter 'second' is required" not in result.output


def test_requirement_checks_do_not_report_unactivated_transitive_dependency():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--third")
    @click.option("--second", requires="third")
    @click.option("--first", requires="second")
    def command(first, second, third):
        click.echo(first)

    result = CliRunner().invoke(command, ["--first", "one"])
    assert result.exit_code == 2
    assert "Error: Parameter 'second' is required when 'first' is provided." in result.output
    assert "Parameter 'third' is required" not in result.output


def test_argument_requirement_accepts_string_dependency():
    assert "requires" in inspect.signature(click.argument).parameters

    @click.command()
    @click.option("--token")
    @click.argument("payload", required=False, requires="token")
    def command(payload, token):
        click.echo(payload)

    result = CliRunner().invoke(command, ["data"])
    assert result.exit_code == 2
    assert "Error: Parameter 'token' is required when 'payload' is provided." in result.output


def test_help_bypasses_requirements_and_does_not_change_help_text():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--region", help="The region.")
    @click.option("--feature", help="The feature.", requires="region")
    def dependent(feature, region):
        pass

    @click.command()
    @click.option("--region", help="The region.")
    @click.option("--feature", help="The feature.")
    def independent(feature, region):
        pass

    runner = CliRunner()
    dependent_help = runner.invoke(dependent, ["--help"], prog_name="tool")
    independent_help = runner.invoke(independent, ["--help"], prog_name="tool")
    assert dependent_help.exit_code == 0
    assert independent_help.exit_code == 0
    assert dependent_help.output == independent_help.output


def test_invalid_requires_value_type_is_rejected():
    assert "requires" in inspect.signature(click.option).parameters

    def callback(value):
        return value

    try:
        click.option("--value", requires=42)(callback)
    except TypeError:
        pass
    else:
        assert False, "expected a TypeError for a non-sequence requires value"


def test_invalid_requires_sequence_entry_is_rejected():
    assert "requires" in inspect.signature(click.option).parameters

    def callback(value):
        return value

    try:
        click.option("--value", requires=("other", 3))(callback)
    except TypeError:
        pass
    else:
        assert False, "expected a TypeError for a non-string dependency name"


def test_unknown_and_self_requirements_are_rejected_when_command_is_constructed():
    assert "requires" in inspect.signature(click.option).parameters

    def unknown_callback(value):
        return value

    unknown_decorated = click.option("--value", requires="missing")(unknown_callback)
    try:
        click.command()(unknown_decorated)
    except ValueError:
        pass
    else:
        assert False, "expected a ValueError for an unknown dependency"

    def self_callback(value):
        return value

    self_decorated = click.option("--value", requires="value")(self_callback)
    try:
        click.command()(self_decorated)
    except ValueError:
        pass
    else:
        assert False, "expected a ValueError for a self-dependency"


def test_help_does_not_enforce_runtime_requirements():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--region")
    @click.option("--feature", requires="region")
    def command(feature, region):
        click.echo(feature)

    result = CliRunner().invoke(command, ["--help"])
    assert result.exit_code == 0
    assert "requires" not in result.output
    assert "region" in result.output


def test_existing_envvar_list_uses_first_nonempty_environment_variable():
    @click.command()
    @click.option("--item", envvar=["FIRST_ITEM", "SECOND_ITEM"])
    def command(item):
        click.echo(item)

    result = CliRunner().invoke(
        command,
        [],
        env={"FIRST_ITEM": "", "SECOND_ITEM": "selected"},
    )
    assert result.exit_code == 0
    assert result.output == "selected\n"


def test_existing_option_default_is_used_when_not_provided():
    @click.command()
    @click.option("--item", default="ordinary")
    def command(item):
        click.echo(item)

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 0
    assert result.output == "ordinary\n"
