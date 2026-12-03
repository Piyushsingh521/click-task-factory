import inspect

import click
import pytest
from click.testing import CliRunner


def test_legacy_option_without_dependencies():
    @click.command()
    @click.option("--name")
    def cli(name):
        click.echo(name or "missing")

    result = CliRunner().invoke(cli, ["--name", "Ada"])
    assert result.exit_code == 0
    assert result.output == "Ada\n"


def test_requires_reports_missing_dependency_before_callback():
    assert "requires" in inspect.signature(click.option).parameters
    called = []

    @click.command()
    @click.option("--output", requires="output_format")
    @click.option("--output-format")
    def cli(output, output_format):
        called.append(True)

    result = CliRunner().invoke(cli, ["--output"])
    assert result.exit_code == 2
    assert "Error: Option '--output' requires parameter 'output_format'." in result.output
    assert called == []


def test_requires_accepts_all_dependencies_when_supplied():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--output", requires=("output_format", "encoding"))
    @click.option("--output-format")
    @click.option("--encoding")
    def cli(output, output_format, encoding):
        click.echo(f"{output_format}:{encoding}")

    result = CliRunner().invoke(
        cli,
        ["--output", "--output-format", "csv", "--encoding", "utf-8"],
    )
    assert result.exit_code == 0
    assert result.output == "csv:utf-8\n"


def test_requires_reports_first_missing_dependency_in_sequence():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--output", requires=("second", "first"))
    @click.option("--first")
    @click.option("--second")
    def cli(output, first, second):
        pass

    result = CliRunner().invoke(cli, ["--output"])
    assert result.exit_code == 2
    assert "Error: Option '--output' requires parameter 'second'." in result.output


def test_requires_counts_environment_supplied_dependency():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--output", requires="output_format")
    @click.option("--output-format", envvar="OUTPUT_FORMAT")
    def cli(output, output_format):
        click.echo(output_format)

    result = CliRunner().invoke(cli, ["--output"], env={"OUTPUT_FORMAT": "csv"})
    assert result.exit_code == 0
    assert result.output == "csv\n"


def test_requires_counts_default_map_supplied_dependency():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--output", requires="output_format")
    @click.option("--output-format")
    def cli(output, output_format):
        click.echo(output_format)

    result = CliRunner().invoke(
        cli, ["--output"], default_map={"output_format": "csv"}
    )
    assert result.exit_code == 0
    assert result.output == "csv\n"


def test_requires_counts_non_default_source_even_when_value_equals_default():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--output", requires="output_format")
    @click.option("--output-format", default="csv")
    def cli(output, output_format):
        click.echo(output_format)

    result = CliRunner().invoke(cli, ["--output", "--output-format", "csv"])
    assert result.exit_code == 0
    assert result.output == "csv\n"


def test_requires_is_not_checked_when_dependent_option_is_defaulted():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--output", default="enabled", requires="output_format")
    @click.option("--output-format")
    def cli(output, output_format):
        click.echo(output)

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "enabled\n"


def test_requires_does_not_change_help_or_validate_help_invocation():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command(name="tool")
    @click.option("--output", help="Choose output", requires="output_format")
    @click.option("--output-format", help="Choose a format")
    def with_requires(output, output_format):
        pass

    @click.command(name="tool")
    @click.option("--output", help="Choose output")
    @click.option("--output-format", help="Choose a format")
    def without_requires(output, output_format):
        pass

    runner = CliRunner()
    actual = runner.invoke(with_requires, ["--help"], prog_name="tool")
    expected = runner.invoke(without_requires, ["--help"], prog_name="tool")
    assert actual.exit_code == 0
    assert expected.exit_code == 0
    assert actual.output == expected.output


def test_requires_rejects_invalid_declarations():
    assert "requires" in inspect.signature(click.option).parameters

    with pytest.raises(TypeError):
        click.option("--value", requires=42)

    with pytest.raises(TypeError):
        click.option("--value", requires="")

    with pytest.raises(TypeError):
        click.option("--value", requires=("target", "target"))


def test_requires_rejects_self_and_unknown_parameter_references():
    assert "requires" in inspect.signature(click.option).parameters

    with pytest.raises(TypeError):
        @click.command()
        @click.option("--target", requires="target")
        def self_reference(target):
            pass

    with pytest.raises(TypeError):
        @click.command()
        @click.option("--output", requires="unknown")
        def unknown_reference(output):
            pass
