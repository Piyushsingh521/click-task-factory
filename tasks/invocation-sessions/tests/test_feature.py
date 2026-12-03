import click
import click.testing
import pytest
from click.testing import CliRunner


def test_session_state_lifecycle():
    assert hasattr(CliRunner, "session")
    assert hasattr(click.testing, "CliSession")

    runner = CliRunner()
    session = runner.session()
    assert hasattr(type(session), "__enter__")
    assert hasattr(type(session), "__exit__")
    assert hasattr(type(session), "invoke")
    assert hasattr(type(session), "results")
    assert hasattr(type(session), "last_result")
    assert session.results == ()
    assert session.last_result is None

    @click.command()
    def command():
        click.echo("ran")

    with pytest.raises(RuntimeError):
        session.invoke(command)

    with session as active:
        assert active is session

    with pytest.raises(RuntimeError):
        session.__enter__()
    with pytest.raises(RuntimeError):
        session.invoke(command)


def test_session_invocation_matches_runner():
    assert hasattr(CliRunner, "session")
    assert hasattr(click.testing, "CliSession")

    runner = CliRunner()
    session = runner.session()
    assert hasattr(type(session), "invoke")
    assert hasattr(type(session), "results")
    assert hasattr(type(session), "last_result")

    @click.command()
    @click.option("--value", envvar="SESSION_VALUE", prompt=True)
    @click.pass_context
    def command(ctx, value):
        click.echo(click.style(f"{value}:{ctx.obj}", fg="red"))

    with session:
        prompted = session.invoke(command, input="typed\n", env={}, color=True, obj="extra")
        overridden = session.invoke(
            command, args=["--value", "argument"], env={"SESSION_VALUE": "from-env"}, color=True, obj="extra"
        )

    direct_prompted = runner.invoke(command, input="typed\n", env={}, color=True, obj="extra")
    direct_overridden = runner.invoke(
        command, args=["--value", "argument"], env={"SESSION_VALUE": "from-env"}, color=True, obj="extra"
    )
    assert (prompted.exit_code, prompted.output, prompted.stderr) == (
        direct_prompted.exit_code,
        direct_prompted.output,
        direct_prompted.stderr,
    )
    assert (overridden.exit_code, overridden.output, overridden.stderr) == (
        direct_overridden.exit_code,
        direct_overridden.output,
        direct_overridden.stderr,
    )
    assert "typed:extra" in prompted.output
    assert "argument:extra" in overridden.output


def test_session_tracks_results_and_exceptions():
    assert hasattr(CliRunner, "session")
    assert hasattr(click.testing, "CliSession")

    runner = CliRunner()
    session = runner.session()
    assert hasattr(type(session), "invoke")
    assert hasattr(type(session), "results")
    assert hasattr(type(session), "last_result")

    @click.command()
    @click.argument("value")
    def command(value):
        click.echo(value)

    @click.command()
    def failing_command():
        raise ValueError("command failed")

    with session as active:
        assert active.results == ()
        assert active.last_result is None
        first = active.invoke(command, ["first"])
        snapshot = active.results
        assert isinstance(snapshot, tuple)
        assert snapshot == (first,)
        assert active.last_result is first

        second = active.invoke(command, ["second"])
        assert active.results == (first, second)
        assert active.last_result is second
        assert snapshot == (first,)

        with pytest.raises(ValueError, match="command failed"):
            active.invoke(failing_command, catch_exceptions=False)
        assert active.results == (first, second)
        assert active.last_result is second


def test_session_exit_preserves_results_and_propagates():
    assert hasattr(CliRunner, "session")
    assert hasattr(click.testing, "CliSession")

    runner = CliRunner()
    session = runner.session()
    assert hasattr(type(session), "__enter__")
    assert hasattr(type(session), "__exit__")
    assert hasattr(type(session), "invoke")
    assert hasattr(type(session), "results")
    assert hasattr(type(session), "last_result")

    @click.command()
    def command():
        click.echo("saved")

    with pytest.raises(LookupError, match="body failure"):
        with session as active:
            result = active.invoke(command)
            raise LookupError("body failure")

    assert session.results == (result,)
    assert session.last_result is result
    with pytest.raises(RuntimeError):
        session.invoke(command)


def test_session_help_and_exit_codes_match_runner():
    assert hasattr(CliRunner, "session")
    assert hasattr(click.testing, "CliSession")

    runner = CliRunner()
    session = runner.session()
    assert hasattr(type(session), "invoke")

    @click.command()
    @click.option("--value", help="A value for this command.")
    def command(value):
        click.echo(value or "empty")

    with session:
        session_help = session.invoke(command, ["--help"], prog_name="same-program")
        session_success = session.invoke(command, ["--value", "ok"], prog_name="same-program")
        session_failure = session.invoke(command, ["--unknown"], prog_name="same-program")

    direct_help = runner.invoke(command, ["--help"], prog_name="same-program")
    direct_success = runner.invoke(command, ["--value", "ok"], prog_name="same-program")
    direct_failure = runner.invoke(command, ["--unknown"], prog_name="same-program")
    assert (session_help.exit_code, session_help.output) == (direct_help.exit_code, direct_help.output)
    assert (session_success.exit_code, session_success.output) == (direct_success.exit_code, direct_success.output)
    assert (session_failure.exit_code, session_failure.output) == (direct_failure.exit_code, direct_failure.output)


def test_legacy_runner_invocation_remains_unchanged():
    runner = CliRunner()

    @click.command()
    @click.argument("value")
    def command(value):
        click.echo(value)

    result = runner.invoke(command, ["legacy"])
    assert result.exit_code == 0
    assert result.output == "legacy\n"


def test_legacy_runner_catches_command_exception():
    runner = CliRunner()

    @click.command()
    def command():
        raise ValueError("legacy failure")

    result = runner.invoke(command)
    assert result.exit_code == 1
    assert isinstance(result.exception, ValueError)
