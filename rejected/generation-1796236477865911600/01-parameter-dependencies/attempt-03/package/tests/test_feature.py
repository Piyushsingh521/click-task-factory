import inspect

import click
import pytest
from click.testing import CliRunner


def test_option_requires_default_none():
    assert "requires" in inspect.signature(click.Option.__init__).parameters
    param = inspect.signature(click.Option.__init__).parameters["requires"]
    assert param.default is None
    assert param.kind is inspect.Parameter.KEYWORD_ONLY


def test_argument_rejects_requires_keyword():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    def f():
        pass

    with pytest.raises(TypeError):
        click.argument("dest", requires=["alpha"])(f)


def test_option_decorator_forwards_requires():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", is_flag=True, requires=["beta"])
    @click.option("--beta")
    def cmd(alpha, beta):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--alpha"])
    assert result.exit_code == 2
    assert "requires" in result.output


def test_requires_rejects_str_and_bytes():
    assert "requires" in inspect.signature(click.Option.__init__).parameters
    with pytest.raises(TypeError):
        click.Option(["--alpha"], requires="beta")
    with pytest.raises(TypeError):
        click.Option(["--alpha"], requires=b"beta")


def test_requires_rejects_nonstr_items():
    assert "requires" in inspect.signature(click.Option.__init__).parameters
    with pytest.raises(TypeError):
        click.Option(["--alpha"], requires=["beta", 3])
    with pytest.raises(TypeError):
        click.Option(["--alpha"], requires=[None])


def test_requires_uses_param_names_not_flags():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", is_flag=True, requires=["--beta"])
    @click.option("--beta")
    def cmd(alpha, beta):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--alpha", "--beta", "1"])
    assert isinstance(result.exception, RuntimeError)


def test_requires_ignored_when_option_not_supplied():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", is_flag=True, requires=["beta"])
    @click.option("--beta")
    def cmd(alpha, beta):
        click.echo("ran")

    result = CliRunner().invoke(cmd, [])
    assert result.exit_code == 0
    assert "ran" in result.output


def test_default_valued_option_does_not_trigger():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", default="x", requires=["beta"])
    @click.option("--beta")
    def cmd(alpha, beta):
        click.echo(f"{alpha} {beta}")

    result = CliRunner().invoke(cmd, [])
    assert result.exit_code == 0
    assert "x None" in result.output


def test_envvar_supplied_dependency_satisfies():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", requires=["beta"])
    @click.option("--beta", envvar="BETA_VALUE")
    def cmd(alpha, beta):
        click.echo(f"{alpha} {beta}")

    result = CliRunner().invoke(
        cmd, ["--alpha", "1"], env={"BETA_VALUE": "2"}
    )
    assert result.exit_code == 0
    assert "1 2" in result.output


def test_default_valued_dependency_is_missing():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", requires=["beta"])
    @click.option("--beta", default="b")
    def cmd(alpha, beta):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--alpha", "1"])
    assert result.exit_code == 2
    assert "Option '--alpha' requires '--beta'." in result.output


def test_argument_dependency_name_in_message():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", requires=["dest"])
    @click.argument("dest", required=False)
    def cmd(alpha, dest):
        click.echo(f"{alpha} {dest}")

    missing = CliRunner().invoke(cmd, ["--alpha", "1"])
    assert missing.exit_code == 2
    assert "Option '--alpha' requires 'dest'." in missing.output

    supplied = CliRunner().invoke(cmd, ["--alpha", "1", "x"])
    assert supplied.exit_code == 0
    assert "1 x" in supplied.output


def test_message_uses_first_flags():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("-a", "--alpha", requires=["beta"])
    @click.option("-b", "--beta")
    def cmd(alpha, beta):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["-a", "1"])
    assert result.exit_code == 2
    assert "Option '-a' requires '-b'." in result.output


def test_check_runs_after_eager_callback_before_command():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    def early_cb(ctx, param, value):
        if value:
            click.echo("eager ran")
        return value

    @click.command(name="cmd")
    @click.option("--early", is_flag=True, is_eager=True,
                  expose_value=False, callback=early_cb)
    @click.option("--alpha", is_flag=True, requires=["beta"])
    @click.option("--beta")
    def cmd(alpha, beta):
        click.echo("command ran")

    result = CliRunner().invoke(cmd, ["--early", "--alpha"])
    assert result.exit_code == 2
    assert "eager ran" in result.output
    assert "command ran" not in result.output


def test_unknown_dependency_raises_runtime_error():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", is_flag=True, requires=["nope"])
    def cmd(alpha):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--alpha"])
    assert isinstance(result.exception, RuntimeError)
    message = str(result.exception)
    assert "nope" in message
    assert "alpha" in message


def test_unknown_dependency_unchecked_when_unsupplied():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", is_flag=True, requires=["nope"])
    def cmd(alpha):
        click.echo("ran")

    result = CliRunner().invoke(cmd, [])
    assert result.exception is None
    assert result.exit_code == 0
    assert "ran" in result.output


def test_first_missing_dependency_reported():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", is_flag=True, requires=["beta", "gamma"])
    @click.option("--beta")
    @click.option("--gamma")
    def cmd(alpha, beta, gamma):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--alpha"])
    assert result.exit_code == 2
    assert "'--beta'" in result.output
    assert "'--gamma'" not in result.output
    assert result.output.count("requires '") == 1


def test_requires_not_transitive():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--a", "a_flag", is_flag=True, requires=["b_flag"])
    @click.option("--b", "b_flag", is_flag=True, requires=["c_val"])
    @click.option("--c", "c_val")
    def cmd(a_flag, b_flag, c_val):
        click.echo("ran")

    only_a = CliRunner().invoke(cmd, ["--a"])
    assert only_a.exit_code == 2
    assert "'--b'" in only_a.output
    assert "'--c'" not in only_a.output

    a_and_b = CliRunner().invoke(cmd, ["--a", "--b"])
    assert a_and_b.exit_code == 2
    assert "'--c'" in a_and_b.output

    full = CliRunner().invoke(cmd, ["--a", "--b", "--c", "1"])
    assert full.exit_code == 0


def test_usage_error_exit_code_and_output():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", requires=["beta"])
    @click.option("--beta")
    def cmd(alpha, beta):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--alpha", "1"])
    assert result.exit_code == 2
    assert "Usage:" in result.output
    assert "Error:" in result.output
    assert "ran" not in result.output


def test_successful_invocation_exit_zero():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", requires=["beta"])
    @click.option("--beta")
    def cmd(alpha, beta):
        click.echo(f"{alpha} {beta}")

    result = CliRunner().invoke(cmd, ["--alpha", "1", "--beta", "2"])
    assert result.exception is None
    assert result.exit_code == 0
    assert "1 2" in result.output


def test_runtime_error_not_converted_to_exit_code():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", is_flag=True, requires=["nope"])
    def cmd(alpha):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--alpha"])
    assert isinstance(result.exception, RuntimeError)
    assert result.exit_code != 2


def test_help_unchanged_with_requires():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", requires=["beta"], help="Alpha value.")
    @click.option("--beta", help="Beta value.")
    def with_requires(alpha, beta):
        click.echo("ran")

    @click.command(name="cmd")
    @click.option("--alpha", help="Alpha value.")
    @click.option("--beta", help="Beta value.")
    def without_requires(alpha, beta):
        click.echo("ran")

    with_out = CliRunner().invoke(with_requires, ["--help"])
    without_out = CliRunner().invoke(without_requires, ["--help"])
    assert with_out.exit_code == 0
    assert with_out.output == without_out.output
    assert "requires" not in with_out.output


def test_empty_requires_is_noop():
    assert "requires" in inspect.signature(click.Option.__init__).parameters

    @click.command(name="cmd")
    @click.option("--alpha", requires=[])
    def cmd(alpha):
        click.echo(f"alpha={alpha}")

    result = CliRunner().invoke(cmd, ["--alpha", "1"])
    assert result.exit_code == 0
    assert "alpha=1" in result.output


def test_legacy_envvar_first_nonempty():
    @click.command()
    @click.option("--name", envvar=["FEAT_A", "FEAT_B"])
    def cmd(name):
        click.echo(name)

    result = CliRunner().invoke(cmd, [], env={"FEAT_A": "", "FEAT_B": "second"})
    assert result.exit_code == 0
    assert result.output.strip() == "second"
