import inspect

import click
import pytest
from click.testing import CliRunner


def test_requires_is_forwarded_and_declares_a_dependency():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", requires=("secondary",))
    @click.option("--secondary")
    def cli(primary, secondary):
        click.echo(f"{primary}:{secondary}")

    result = CliRunner().invoke(cli, ["--primary", "one", "--secondary", "two"])
    assert result.exit_code == 0
    assert result.output == "one:two\n"


def test_requires_defaults_to_no_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters
    option = click.Option(["--value"])
    assert option.requires == ()

    @click.command()
    @click.option("--value")
    def cli(value):
        click.echo("ran")

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "ran\n"


def test_requires_rejects_malformed_entries():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    with pytest.raises(TypeError):
        click.Option(["--value"], requires="other")
    with pytest.raises(TypeError):
        click.Option(["--value"], requires=("other", 1))
    with pytest.raises(ValueError):
        click.Option(["--value"], requires=("",))
    with pytest.raises(ValueError):
        click.Option(["--value"], requires=("other", "other"))


def test_command_rejects_unknown_self_and_argument_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    with pytest.raises(ValueError):
        @click.command()
        @click.option("--primary", requires=("missing",))
        def unknown(primary):
            pass

    with pytest.raises(ValueError):
        @click.command()
        @click.option("--primary", requires=("primary",))
        def self_dependency(primary):
            pass

    with pytest.raises(ValueError):
        @click.command()
        @click.argument("secondary", required=False)
        @click.option("--primary", requires=("secondary",))
        def argument_dependency(primary, secondary):
            pass


def test_missing_dependency_has_the_missing_parameter_and_current_context():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", requires=("secondary",))
    @click.option("--secondary")
    def cli(primary, secondary):
        pass

    with pytest.raises(click.MissingParameter) as exc_info:
        cli.main(args=["--primary", "one"], standalone_mode=False)

    error = exc_info.value
    assert error.message == "Option 'primary' requires option 'secondary'."
    assert error.param.name == "secondary"
    assert error.ctx is not None


def test_cli_dependency_error_has_status_two_and_skips_callback():
    assert "requires" in inspect.signature(click.Option.__init__).parameters
    called = []

    @click.command()
    @click.option("--primary", requires=("secondary",))
    @click.option("--secondary")
    def cli(primary, secondary):
        called.append(True)

    result = CliRunner().invoke(cli, ["--primary", "one"])
    assert result.exit_code == 2
    assert "Error: Option 'primary' requires option 'secondary'." in result.output
    assert called == []


def test_default_source_does_not_satisfy_but_default_map_does():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", requires=("secondary",))
    @click.option("--secondary", default="ordinary-default")
    def cli(primary, secondary):
        click.echo(f"{primary}:{secondary}")

    runner = CliRunner()
    ordinary_default = runner.invoke(cli, ["--primary", "one"])
    assert ordinary_default.exit_code == 2
    assert "requires option 'secondary'" in ordinary_default.output

    from_default_map = runner.invoke(
        cli, ["--primary", "one"], default_map={"secondary": "mapped"}
    )
    assert from_default_map.exit_code == 0
    assert from_default_map.output == "one:mapped\n"


def test_default_map_source_does_not_trigger_a_dependency():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", requires=("secondary",))
    @click.option("--secondary")
    def cli(primary, secondary):
        click.echo("ran")

    result = CliRunner().invoke(cli, [], default_map={"primary": "mapped"})
    assert result.exit_code == 0
    assert result.output == "ran\n"


def test_environment_sources_trigger_and_satisfy_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", envvar="PRIMARY", requires=("secondary",))
    @click.option("--secondary", envvar="SECONDARY")
    def cli(primary, secondary):
        click.echo(f"{primary}:{secondary}")

    runner = CliRunner()
    missing = runner.invoke(cli, [], env={"PRIMARY": "one"})
    assert missing.exit_code == 2
    assert "Error: Option 'primary' requires option 'secondary'." in missing.output

    supplied = runner.invoke(
        cli, [], env={"PRIMARY": "one", "SECONDARY": "two"}
    )
    assert supplied.exit_code == 0
    assert supplied.output == "one:two\n"


def test_prompt_source_triggers_dependency_check():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", prompt=True, requires=("secondary",))
    @click.option("--secondary")
    def cli(primary, secondary):
        click.echo("ran")

    result = CliRunner().invoke(cli, [], input="one\n")
    assert result.exit_code == 2
    assert "Error: Option 'primary' requires option 'secondary'." in result.output


def test_first_unsatisfied_dependency_is_reported_in_declaration_order():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary", requires=("second", "third"))
    @click.option("--second")
    @click.option("--third")
    def cli(primary, second, third):
        pass

    with pytest.raises(click.MissingParameter) as exc_info:
        cli.main(args=["--primary", "one"], standalone_mode=False)
    assert exc_info.value.message == "Option 'primary' requires option 'second'."
    assert exc_info.value.param.name == "second"


def test_help_is_unchanged_and_does_not_check_dependencies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option("--primary")
    @click.option("--secondary")
    def plain(primary, secondary):
        pass

    @click.command()
    @click.option("--primary", requires=("secondary",))
    @click.option("--secondary")
    def dependent(primary, secondary):
        pass

    runner = CliRunner()
    plain_help = runner.invoke(plain, ["--help"], prog_name="sample")
    dependent_help = runner.invoke(dependent, ["--help"], prog_name="sample")
    assert plain_help.exit_code == 0
    assert dependent_help.exit_code == 0
    assert dependent_help.output == plain_help.output


def test_legacy_envvar_list_uses_first_non_empty_value():
    @click.command()
    @click.option("--value", envvar=["PRIMARY_VALUE", "SECONDARY_VALUE"])
    def cli(value):
        click.echo(value)

    result = CliRunner().invoke(
        cli, [], env={"PRIMARY_VALUE": "", "SECONDARY_VALUE": "second"}
    )
    assert result.exit_code == 0
    assert result.output == "second\n"
