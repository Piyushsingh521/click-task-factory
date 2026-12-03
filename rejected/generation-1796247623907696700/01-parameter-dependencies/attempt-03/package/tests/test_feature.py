import inspect

import click
from click.testing import CliRunner


def test_option_dependency_missing_reports_dependency_and_skips_callback():
    assert "requires" in inspect.signature(click.option).parameters
    called = []

    @click.command()
    @click.option("--dependency")
    @click.option("--feature", requires="dependency")
    def command(dependency, feature):
        called.append(True)

    result = CliRunner().invoke(command, ["--feature", "enabled"])
    assert result.exit_code == 2
    assert "Missing option '--dependency'" in result.output
    assert called == []


def test_option_dependencies_report_first_missing_in_declared_order():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--first")
    @click.option("--second")
    @click.option("--feature", requires=["second", "first"])
    def command(first, second, feature):
        return "called"

    result = CliRunner().invoke(command, ["--feature", "enabled"])
    assert result.exit_code == 2
    assert "Missing option '--second'" in result.output
    assert "Missing option '--first'" not in result.output


def test_option_dependency_supplied_on_command_line_succeeds():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependency")
    @click.option("--feature", requires="dependency")
    def command(dependency, feature):
        click.echo(f"{dependency}:{feature}")

    result = CliRunner().invoke(
        command, ["--dependency", "provided", "--feature", "enabled"]
    )
    assert result.exit_code == 0
    assert result.output == "provided:enabled\n"


def test_option_dependency_environment_and_default_map_sources_count_as_supplied():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependency", envvar="DEPENDENCY")
    @click.option("--feature", requires="dependency")
    def command(dependency, feature):
        click.echo(f"{dependency}:{feature}")

    runner = CliRunner()
    environment_result = runner.invoke(
        command,
        ["--feature", "enabled"],
        env={"DEPENDENCY": "from-env"},
    )
    assert environment_result.exit_code == 0
    assert environment_result.output == "from-env:enabled\n"

    default_map_result = runner.invoke(
        command,
        ["--feature", "enabled"],
        default_map={"dependency": "from-map"},
    )
    assert default_map_result.exit_code == 0
    assert default_map_result.output == "from-map:enabled\n"


def test_prompt_source_counts_as_a_supplied_dependency():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependency", prompt=True)
    @click.option("--feature", requires="dependency")
    def command(dependency, feature):
        click.echo(f"{dependency}:{feature}")

    result = CliRunner().invoke(
        command, ["--feature", "enabled"], input="from-prompt\n"
    )
    assert result.exit_code == 0
    assert "from-prompt:enabled" in result.output


def test_ordinary_default_does_not_supply_a_dependency():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependency", default="ordinary-default")
    @click.option("--feature", requires="dependency")
    def command(dependency, feature):
        return "called"

    result = CliRunner().invoke(command, ["--feature", "enabled"])
    assert result.exit_code == 2
    assert "Missing option '--dependency'" in result.output


def test_default_source_for_requiring_parameter_does_not_activate_dependencies():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependency")
    @click.option("--feature", default="ordinary-default", requires="dependency")
    def command(dependency, feature):
        click.echo(feature)

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 0
    assert result.output == "ordinary-default\n"


def test_argument_can_require_an_option_and_accept_a_supplied_dependency():
    assert "requires" in inspect.signature(click.argument).parameters

    @click.command()
    @click.option("--mode")
    @click.argument("item", requires="mode")
    def command(item, mode):
        click.echo(f"{item}:{mode}")

    runner = CliRunner()
    missing_result = runner.invoke(command, ["item"])
    assert missing_result.exit_code == 2
    assert "Missing option '--mode'" in missing_result.output

    supplied_result = runner.invoke(command, ["--mode", "fast", "item"])
    assert supplied_result.exit_code == 0
    assert supplied_result.output == "item:fast\n"


def test_argument_can_require_another_argument():
    assert "requires" in inspect.signature(click.argument).parameters

    @click.command()
    @click.argument("dependency")
    @click.argument("item", requires="dependency")
    def command(item, dependency):
        click.echo(f"{item}:{dependency}")

    result = CliRunner().invoke(command, ["item", "value"])
    assert result.exit_code == 0
    assert result.output == "item:value\n"


def test_invalid_option_dependency_declarations_are_rejected_on_construction():
    assert "requires" in inspect.signature(click.option).parameters

    def build_command(requires):
        @click.command()
        @click.option("--feature", requires=requires)
        def command(feature):
            return feature

        return command

    invalid_values = [
        "unknown",
        "WrongCase",
        "feature",
        ["dependency", "dependency"],
        "",
        42,
    ]
    for invalid_value in invalid_values:
        try:
            build_command(invalid_value)
        except ValueError:
            pass
        else:
            assert False, f"Expected ValueError for requires={invalid_value!r}"


def test_invalid_argument_dependency_declarations_are_rejected_on_construction():
    assert "requires" in inspect.signature(click.argument).parameters

    def build_command(requires):
        @click.command()
        @click.argument("item", requires=requires)
        def command(item):
            return item

        return command

    invalid_values = ["unknown", "Item", "item", ["other", "other"], "", None]
    for invalid_value in invalid_values:
        try:
            build_command(invalid_value)
        except ValueError:
            pass
        else:
            assert False, f"Expected ValueError for requires={invalid_value!r}"


def test_help_is_unchanged_and_does_not_validate_dependencies():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--dependency")
    @click.option("--feature", requires="dependency")
    def dependent_command(dependency, feature):
        return None

    @click.command()
    @click.option("--dependency")
    @click.option("--feature")
    def ordinary_command(dependency, feature):
        return None

    runner = CliRunner()
    dependent_help = runner.invoke(
        dependent_command, ["--help"], prog_name="same-program"
    )
    ordinary_help = runner.invoke(
        ordinary_command, ["--help"], prog_name="same-program"
    )
    assert dependent_help.exit_code == 0
    assert ordinary_help.exit_code == 0
    assert dependent_help.output == ordinary_help.output
    assert "requires" not in dependent_help.output


def test_option_without_requires_retains_normal_invocation_behavior():
    @click.command()
    @click.option("--value", default="default-value")
    def command(value):
        click.echo(value)

    result = CliRunner().invoke(command, [])
    assert result.exit_code == 0
    assert result.output == "default-value\n"
