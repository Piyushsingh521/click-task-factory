import inspect

import click
from click.testing import CliRunner


def _guard_requires_on_option():
    assert "requires" in inspect.signature(click.Option.__init__).parameters, (
        "Option.__init__ has no 'requires' keyword"
    )


def _raises_type_error(fn):
    try:
        fn()
    except TypeError:
        return True
    return False


def _build_cmd(calls=None):
    @click.command()
    @click.option("--input-dir", envvar=None)
    @click.option("--output", requires=["input_dir"])
    def cmd(input_dir, output):
        if calls is not None:
            calls.append((input_dir, output))
        click.echo(f"ok {input_dir} {output}")

    return cmd


def test_requires_default_none_and_empty_accepted():
    _guard_requires_on_option()
    opt_none = click.Option(["--output"], requires=None)
    opt_empty = click.Option(["--output"], requires=[])
    assert opt_none is not None
    assert opt_empty is not None


def test_requires_satisfied_on_commandline_passes():
    _guard_requires_on_option()
    calls = []
    cmd = _build_cmd(calls)
    result = CliRunner().invoke(cmd, ["--input-dir", "in", "--output", "out"])
    assert result.exit_code == 0, result.output
    assert calls == [("in", "out")]


def test_requires_not_evaluated_when_option_absent():
    _guard_requires_on_option()
    cmd = _build_cmd()
    result = CliRunner().invoke(cmd, ["--input-dir", "in"])
    assert result.exit_code == 0, result.output


def test_requires_default_value_does_not_satisfy():
    _guard_requires_on_option()

    @click.command()
    @click.option("--input-dir", default="fallback")
    @click.option("--output", requires=["input_dir"])
    def cmd(input_dir, output):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--output", "out"])
    assert result.exit_code == 2, result.output
    assert "requires" in result.output


def test_requires_violation_is_usage_error_exit_2():
    _guard_requires_on_option()
    cmd = _build_cmd()
    result = CliRunner().invoke(cmd, ["--output", "out"])
    assert result.exit_code == 2, result.output
    assert "Usage:" in result.output
    assert "Error:" in result.output


def test_requires_message_lists_missing_in_order():
    _guard_requires_on_option()

    @click.command()
    @click.option("--input-dir")
    @click.option("--mode")
    @click.option("--output", requires=["input_dir", "mode"])
    def cmd(input_dir, mode, output):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--output", "out"])
    assert result.exit_code == 2, result.output
    assert "option --output requires: --input-dir, --mode" in result.output


def test_requires_partial_missing_lists_only_unsatisfied():
    _guard_requires_on_option()

    @click.command()
    @click.option("--input-dir")
    @click.option("--mode")
    @click.option("--output", requires=["input_dir", "mode"])
    def cmd(input_dir, mode, output):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--output", "out", "--mode", "fast"])
    assert result.exit_code == 2, result.output
    assert "option --output requires: --input-dir" in result.output
    assert "--mode" not in result.output.split("requires:")[-1]


def test_requires_envvar_counts_as_supplied():
    _guard_requires_on_option()

    @click.command()
    @click.option("--input-dir", envvar="INPUT_DIR_FOR_TEST")
    @click.option("--output", requires=["input_dir"])
    def cmd(input_dir, output):
        click.echo(f"ok {input_dir} {output}")

    result = CliRunner().invoke(
        cmd, ["--output", "out"], env={"INPUT_DIR_FOR_TEST": "from-env"}
    )
    assert result.exit_code == 0, result.output
    assert "ok from-env out" in result.output


def test_requires_violation_skips_callback():
    _guard_requires_on_option()
    calls = []
    cmd = _build_cmd(calls)
    result = CliRunner().invoke(cmd, ["--output", "out"])
    assert result.exit_code == 2, result.output
    assert calls == []


def test_requires_unknown_name_raises_runtime_error():
    _guard_requires_on_option()

    @click.command()
    @click.option("--output", requires=["missing_name"])
    def cmd(output):
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--output", "out"])
    assert isinstance(result.exception, RuntimeError), repr(result.exception)
    assert "missing_name" in str(result.exception)
    assert "output" in str(result.exception)
    assert result.exit_code != 0


def test_requires_unknown_name_not_checked_at_construction():
    _guard_requires_on_option()

    @click.command()
    @click.option("--output", requires=["missing_name"])
    def cmd(output):
        click.echo("ran")

    result = CliRunner().invoke(cmd, [])
    assert result.exit_code == 0, result.output


def test_requires_is_one_way():
    _guard_requires_on_option()
    calls = []
    cmd = _build_cmd(calls)
    result = CliRunner().invoke(cmd, ["--input-dir", "in"])
    assert result.exit_code == 0, result.output
    assert calls == [("in", None)]


def test_requires_bare_str_rejected():
    _guard_requires_on_option()
    raised = _raises_type_error(
        lambda: click.Option(["--output"], requires="input_dir")
    )
    assert raised, "bare str requires should raise TypeError"


def test_requires_non_str_element_rejected():
    _guard_requires_on_option()
    raised_elem = _raises_type_error(
        lambda: click.Option(["--output"], requires=[1])
    )
    raised_int = _raises_type_error(
        lambda: click.Option(["--output"], requires=5)
    )
    assert raised_elem, "non-str element should raise TypeError"
    assert raised_int, "non-sequence requires should raise TypeError"


def test_argument_rejects_requires():
    _guard_requires_on_option()
    raised = _raises_type_error(
        lambda: click.Argument(["target"], requires=["input_dir"])
    )
    assert raised, "Argument must not accept requires"


def test_requires_absent_from_help():
    _guard_requires_on_option()
    cmd = _build_cmd()
    result = CliRunner().invoke(cmd, ["--help"])
    assert result.exit_code == 0, result.output
    assert "requires" not in result.output
    assert "--output" in result.output


def test_plain_option_without_requires_unchanged():
    @click.command()
    @click.option("--name", default="world")
    def cmd(name):
        click.echo(f"hello {name}")

    result = CliRunner().invoke(cmd, [])
    assert result.exit_code == 0
    assert result.output == "hello world\n"
