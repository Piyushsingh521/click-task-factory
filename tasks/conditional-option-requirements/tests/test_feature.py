import inspect

import click
import pytest
from click.testing import CliRunner


def test_requires_string_reports_missing_parameter_as_usage_error():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", requires="target")
    @click.option("--target")
    def cli(source, target):
        pass

    result = CliRunner().invoke(cli, ["--source", "value"])
    assert result.exit_code == 2
    assert "'target' is required when 'source' is provided." in result.output


def test_missing_dependency_exposes_parameter_and_context():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", requires="target")
    @click.option("--target")
    def cli(source, target):
        pass

    with pytest.raises(click.MissingParameter) as exc_info:
        cli.main(["--source", "value"], standalone_mode=False)

    error = exc_info.value
    assert error.message == "'target' is required when 'source' is provided."
    assert error.param.name == "target"
    assert error.ctx.command is cli


def test_string_requirement_is_satisfied_by_command_line_value():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", requires="target")
    @click.option("--target")
    def cli(source, target):
        click.echo(f"{source}:{target}")

    result = CliRunner().invoke(cli, ["--source", "one", "--target", "two"])
    assert result.exit_code == 0
    assert result.output == "one:two\n"


def test_default_declaring_option_does_not_activate_requirement():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", default="preset", requires="target")
    @click.option("--target")
    def cli(source, target):
        click.echo(source)

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "preset\n"


def test_default_dependency_value_does_not_satisfy_requirement():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", requires="target")
    @click.option("--target", default="preset")
    def cli(source, target):
        pass

    result = CliRunner().invoke(cli, ["--source", "value"])
    assert result.exit_code == 2
    assert "'target' is required when 'source' is provided." in result.output


def test_environment_variable_source_activates_requirement():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", envvar="SOURCE", requires="target")
    @click.option("--target")
    def cli(source, target):
        pass

    result = CliRunner().invoke(cli, [], env={"SOURCE": "from-env"})
    assert result.exit_code == 2
    assert "'target' is required when 'source' is provided." in result.output


def test_environment_variable_dependency_satisfies_requirement():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", requires="target")
    @click.option("--target", envvar="TARGET")
    def cli(source, target):
        click.echo(target)

    result = CliRunner().invoke(
        cli, ["--source", "value"], env={"TARGET": "from-env"}
    )
    assert result.exit_code == 0
    assert result.output == "from-env\n"


def test_prompted_source_activates_requirement():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", prompt=True, requires="target")
    @click.option("--target")
    def cli(source, target):
        pass

    result = CliRunner().invoke(cli, [], input="prompted-value\n")
    assert result.exit_code == 2
    assert "'target' is required when 'source' is provided." in result.output


def test_sequence_reports_first_missing_dependency_in_declared_order():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", requires=("second", "first"))
    @click.option("--first")
    @click.option("--second")
    def cli(source, first, second):
        pass

    result = CliRunner().invoke(cli, ["--source", "value"])
    assert result.exit_code == 2
    assert "'second' is required when 'source' is provided." in result.output


def test_active_declaring_options_are_checked_in_parameter_order():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--first", requires=("alpha", "beta"))
    @click.option("--second", requires="gamma")
    @click.option("--alpha")
    @click.option("--beta")
    @click.option("--gamma")
    def cli(first, second, alpha, beta, gamma):
        pass

    result = CliRunner().invoke(cli, ["--first", "1", "--second", "2"])
    assert result.exit_code == 2
    assert "'alpha' is required when 'first' is provided." in result.output


def test_non_string_member_in_requirement_sequence_is_rejected():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    with pytest.raises(TypeError):

        @click.command()
        @click.option("--source", requires=["target", 3])
        def cli(source):
            pass


def test_empty_requirement_name_is_rejected():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    with pytest.raises(ValueError):

        @click.command()
        @click.option("--source", requires="")
        def cli(source):
            pass


def test_unknown_requirement_name_is_rejected_when_command_is_constructed():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    with pytest.raises(TypeError):

        @click.command()
        @click.option("--source", requires="absent")
        def cli(source):
            pass


def test_empty_requirement_sequence_has_no_effect():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", requires=[])
    def cli(source):
        click.echo(source)

    result = CliRunner().invoke(cli, ["--source", "value"])
    assert result.exit_code == 0
    assert result.output == "value\n"


def test_help_is_unchanged_and_does_not_enforce_requirements():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--source", help="Source value.")
    @click.option("--target", help="Target value.")
    def plain(source, target):
        pass

    @click.command()
    @click.option("--source", help="Source value.", requires="target")
    @click.option("--target", help="Target value.")
    def dependent(source, target):
        pass

    runner = CliRunner()
    plain_result = runner.invoke(plain, ["--help"], prog_name="same-program")
    dependent_result = runner.invoke(
        dependent, ["--help"], prog_name="same-program"
    )
    assert plain_result.exit_code == 0
    assert dependent_result.exit_code == 0
    assert dependent_result.output == plain_result.output
    assert "requires" not in dependent_result.output


def test_legacy_envvar_list_uses_first_non_empty_variable():
    @click.command()
    @click.option("--value", envvar=["FIRST_VALUE", "SECOND_VALUE"])
    def cli(value):
        click.echo(value)

    result = CliRunner().invoke(
        cli,
        [],
        env={"FIRST_VALUE": "", "SECOND_VALUE": "second"},
    )
    assert result.exit_code == 0
    assert result.output == "second\n"
