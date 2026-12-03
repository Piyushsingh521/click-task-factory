import inspect

import click
from click.testing import CliRunner


def test_legacy_option_invocation():
    @click.command()
    @click.option("--name", default="world")
    def cli(name):
        click.echo(f"hello {name}")

    result = CliRunner().invoke(cli, ["--name", "Ada"])
    assert result.exit_code == 0
    assert result.output == "hello Ada\n"


def test_requires_accepts_a_single_parameter_name():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--trigger", is_flag=True, requires="target")
    @click.option("--target", is_flag=True)
    def cli(trigger, target):
        click.echo(f"{trigger}:{target}")

    result = CliRunner().invoke(cli, ["--trigger", "--target"])
    assert result.exit_code == 0
    assert result.output == "True:True\n"


def test_requires_sequence_checks_names_in_declared_order():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--trigger", is_flag=True, requires=("first", "second"))
    @click.option("--first", is_flag=True)
    @click.option("--second", is_flag=True)
    def cli(trigger, first, second):
        click.echo("called")

    result = CliRunner().invoke(cli, ["--trigger"])
    assert result.exit_code == 2
    assert result.output == (
        "Usage: cli [OPTIONS]\n"
        "Error: Option 'trigger' requires option 'first'.\n"
    )
    assert "called" not in result.output


def test_requires_rejects_unknown_argument_and_self_targets():
    assert "requires" in inspect.signature(click.option).parameters

    def make_unknown_target():
        @click.command()
        @click.option("--trigger", is_flag=True, requires="missing")
        def cli(trigger):
            pass

        return cli

    def make_argument_target():
        @click.command()
        @click.argument("target")
        @click.option("--trigger", is_flag=True, requires="target")
        def cli(trigger, target):
            pass

        return cli

    def make_self_target():
        @click.command()
        @click.option("--trigger", is_flag=True, requires="trigger")
        def cli(trigger):
            pass

        return cli

    cases = (
        (make_unknown_target, "missing"),
        (make_argument_target, "target"),
        (make_self_target, "trigger"),
    )
    for make_command, target in cases:
        try:
            make_command()
        except ValueError as error:
            assert str(error) == (
                "requires for parameter 'trigger' must name a different option "
                f"on the same command: '{target}'"
            )
        else:
            raise AssertionError("invalid requires target was accepted")


def test_requires_rejects_duplicate_targets():
    assert "requires" in inspect.signature(click.option).parameters

    try:
        @click.command()
        @click.option("--trigger", is_flag=True, requires=("target", "target"))
        @click.option("--target", is_flag=True)
        def cli(trigger, target):
            pass
    except ValueError as error:
        assert str(error) == (
            "requires for parameter 'trigger' contains duplicate option 'target'"
        )
    else:
        raise AssertionError("duplicate requires target was accepted")


def test_default_trigger_does_not_activate_and_default_target_does_not_satisfy():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--trigger", is_flag=True, default=True, requires="target")
    @click.option("--target", is_flag=True, default=True)
    def cli(trigger, target):
        click.echo("called")

    result = CliRunner().invoke(cli)
    assert result.exit_code == 0
    assert result.output == "called\n"

    @click.command()
    @click.option("--trigger", is_flag=True, requires="target")
    @click.option("--target", is_flag=True, default=True)
    def active_cli(trigger, target):
        click.echo("called")

    result = CliRunner().invoke(active_cli, ["--trigger"])
    assert result.exit_code == 2
    assert "Error: Option 'trigger' requires option 'target'.\n" in result.output
    assert "called" not in result.output


def test_default_map_trigger_does_not_activate_dependency():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command(context_settings={"default_map": {"trigger": True}})
    @click.option("--trigger", is_flag=True, requires="target")
    @click.option("--target", is_flag=True)
    def cli(trigger, target):
        click.echo("called")

    result = CliRunner().invoke(cli)
    assert result.exit_code == 0
    assert result.output == "called\n"


def test_environment_source_activates_trigger_and_satisfies_target():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--trigger", envvar="TRIGGER", requires="target")
    @click.option("--target", envvar="TARGET")
    def cli(trigger, target):
        click.echo(f"{trigger}:{target}")

    runner = CliRunner()
    missing = runner.invoke(cli, env={"TRIGGER": "on"})
    assert missing.exit_code == 2
    assert "Error: Option 'trigger' requires option 'target'.\n" in missing.output

    satisfied = runner.invoke(cli, env={"TRIGGER": "on", "TARGET": "ready"})
    assert satisfied.exit_code == 0
    assert satisfied.output == "on:ready\n"


def test_prompt_source_activates_trigger_after_prompt_resolution():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--trigger", prompt=True, requires="target")
    @click.option("--target")
    def cli(trigger, target):
        click.echo("called")

    result = CliRunner().invoke(cli, [], input="prompted\n")
    assert result.exit_code == 2
    assert "Trigger: prompted\n" in result.output
    assert "Error: Option 'trigger' requires option 'target'.\n" in result.output
    assert "called" not in result.output


def test_first_active_trigger_in_command_parameter_order_wins():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--alpha", is_flag=True, requires="alpha_target")
    @click.option("--beta", is_flag=True, requires="beta_target")
    @click.option("--alpha-target", is_flag=True)
    @click.option("--beta-target", is_flag=True)
    def cli(alpha, beta, alpha_target, beta_target):
        click.echo("called")

    first_trigger = next(
        parameter.name
        for parameter in cli.params
        if parameter.name in {"alpha", "beta"}
    )
    expected_target = f"{first_trigger}_target"
    result = CliRunner().invoke(cli, ["--alpha", "--beta"])
    assert result.exit_code == 2
    assert f"Error: Option '{first_trigger}' requires option '{expected_target}'.\n" in result.output
    assert "called" not in result.output


def test_missing_dependency_raises_missing_parameter_with_target_and_context():
    assert "requires" in inspect.signature(click.option).parameters

    calls = []

    @click.command()
    @click.option("--trigger", is_flag=True, requires="target")
    @click.option("--target", is_flag=True)
    def cli(trigger, target):
        calls.append(True)

    try:
        cli.main(args=["--trigger"], prog_name="demo", standalone_mode=False)
    except click.MissingParameter as error:
        target_option = next(parameter for parameter in cli.params if parameter.name == "target")
        assert error.param is target_option
        assert error.ctx is not None
        assert error.ctx.command is cli
        assert error.param_type == "option"
        assert error.message == "Option 'trigger' requires option 'target'."
    else:
        raise AssertionError("missing dependency did not raise MissingParameter")
    assert calls == []


def test_help_does_not_check_requirements_and_matches_unrelated_help():
    assert "requires" in inspect.signature(click.option).parameters

    @click.command()
    @click.option("--trigger", is_flag=True, help="Activate the trigger.")
    @click.option("--target", is_flag=True, help="Provide the target.")
    def baseline_cli(trigger, target):
        pass

    @click.command()
    @click.option("--trigger", is_flag=True, requires="target", help="Activate the trigger.")
    @click.option("--target", is_flag=True, help="Provide the target.")
    def requiring_cli(trigger, target):
        pass

    runner = CliRunner()
    baseline_help = runner.invoke(baseline_cli, ["--help"], prog_name="demo")
    requiring_help = runner.invoke(requiring_cli, ["--help"], prog_name="demo")
    assert baseline_help.exit_code == 0
    assert requiring_help.exit_code == 0
    assert requiring_help.output == baseline_help.output

    activated_help = runner.invoke(requiring_cli, ["--trigger", "--help"], prog_name="demo")
    assert activated_help.exit_code == 0
    assert activated_help.output == baseline_help.output
