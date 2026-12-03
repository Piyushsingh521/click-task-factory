import inspect

import click
from click.testing import CliRunner


def _guard_requires_keyword():
    parameters = inspect.signature(click.option).parameters
    assert "attrs" in parameters
    assert parameters["attrs"].kind is inspect.Parameter.VAR_KEYWORD


def _requires_option(*param_decls, **attrs):
    try:
        return click.option(*param_decls, **attrs)
    except TypeError as exc:
        raise AssertionError("click.option must accept requires through **attrs") from exc


def test_requires_single_option_and_argument():
    _guard_requires_keyword()
    calls = []

    def callback(source, deploy):
        calls.append((source, deploy))

    callback = _requires_option("--deploy", is_flag=True, requires="source")(callback)
    callback = click.argument("source", required=False)(callback)
    command = click.command()(callback)
    runner = CliRunner()

    missing = runner.invoke(command, ["--deploy"])
    assert missing.exit_code == 2
    assert "Parameter 'deploy' requires parameter 'source'." in missing.output

    success = runner.invoke(command, ["input.txt", "--deploy"])
    assert success.exit_code == 0
    assert calls == [("input.txt", True)]

    context = command.make_context("cmd", ["--deploy"])
    try:
        command.invoke(context)
    except click.MissingParameter as exc:
        assert exc.param.name == "source"
        assert exc.message == "Parameter 'deploy' requires parameter 'source'."
    else:
        assert False, "a missing dependency must raise MissingParameter"
    finally:
        context.close()


def test_requires_order_and_duplicate_names():
    _guard_requires_keyword()

    def callback(first, second, deploy):
        return None

    callback = _requires_option(
        "--deploy", is_flag=True, requires=("second", "first", "second")
    )(callback)
    callback = click.option("--second")(callback)
    callback = click.option("--first")(callback)
    command = click.command()(callback)
    context = command.make_context("cmd", ["--deploy", "--first", "one"])
    try:
        command.invoke(context)
    except click.MissingParameter as exc:
        assert exc.param.name == "second"
        assert exc.message == "Parameter 'deploy' requires parameter 'second'."
    else:
        assert False, "the first unsatisfied dependency must be reported"
    finally:
        context.close()


def test_requires_parameter_sources():
    _guard_requires_keyword()

    def callback(target, publish):
        return None

    callback = _requires_option(
        "--publish", is_flag=True, requires="target"
    )(callback)
    callback = click.option("--target")(callback)
    command = click.command(
        context_settings={"default_map": {"target": "from-map"}}
    )(callback)
    runner = CliRunner()

    # A dependent option supplied only by DEFAULT_MAP is inactive.
    inactive = runner.invoke(command, [])
    assert inactive.exit_code == 0

    # A command-line dependent option is active, but DEFAULT_MAP does not
    # satisfy its dependency.
    unsatisfied = runner.invoke(command, ["--publish"])
    assert unsatisfied.exit_code == 2
    assert "Parameter 'publish' requires parameter 'target'." in unsatisfied.output

    # ENVIRONMENT activates the dependent option as well.
    environment = runner.invoke(command, [], env={"PUBLISH": "1"})
    assert environment.exit_code == 2
    assert "Parameter 'publish' requires parameter 'target'." in environment.output

    supplied = runner.invoke(
        command, ["--publish", "--target", "explicit"]
    )
    assert supplied.exit_code == 0


def test_requires_prompt_source_activates_option():
    _guard_requires_keyword()

    def callback(target, publish):
        return None

    callback = _requires_option(
        "--publish", prompt=True, requires="target"
    )(callback)
    callback = click.option("--target")(callback)
    command = click.command()(callback)

    result = CliRunner().invoke(command, [], input="from-prompt\n")
    assert result.exit_code == 2
    assert "Parameter 'publish' requires parameter 'target'." in result.output


def test_requires_construction_validation():
    _guard_requires_keyword()

    def build(requires):
        def callback(target=None, action=False):
            return None

        callback = _requires_option("--action", is_flag=True, requires=requires)(callback)
        callback = click.option("--target")(callback)
        return click.command()(callback)

    # Prove the feature keyword is accepted before checking invalid declarations.
    valid = build("target")
    assert valid.name

    for invalid in (42, ["target", 1], {"target"}):
        try:
            build(invalid)
        except TypeError:
            pass
        else:
            assert False, "invalid requires values must raise TypeError"

    try:
        build("unknown")
    except ValueError:
        pass
    else:
        assert False, "an unknown dependency must raise ValueError"

    try:
        build("action")
    except ValueError:
        pass
    else:
        assert False, "an option cannot require itself"


def test_requires_cli_error_and_help_are_unchanged():
    _guard_requires_keyword()

    def callback(target, deploy):
        return None

    with_dependency = _requires_option(
        "--deploy", is_flag=True, requires="target"
    )(callback)
    with_dependency = click.option("--target", help="Target value")(with_dependency)
    command_with_dependency = click.command()(with_dependency)

    def ordinary_callback(target, deploy):
        return None

    without_dependency = click.option("--deploy", is_flag=True)(ordinary_callback)
    without_dependency = click.option(
        "--target", help="Target value"
    )(without_dependency)
    command_without_dependency = click.command()(without_dependency)

    runner = CliRunner()
    failed = runner.invoke(command_with_dependency, ["--deploy"])
    assert failed.exit_code == 2
    assert "Usage:" in failed.output
    assert "Error: Parameter 'deploy' requires parameter 'target'." in failed.output

    help_with = runner.invoke(
        command_with_dependency, ["--help"], prog_name="same-app"
    )
    help_without = runner.invoke(
        command_without_dependency, ["--help"], prog_name="same-app"
    )
    assert help_with.exit_code == 0
    assert help_with.output == help_without.output
    assert "requires" not in help_with.output


def test_legacy_option_without_requires():
    def callback(value):
        return value

    command = click.command()(click.option("--value", default="default")(callback))
    result = CliRunner().invoke(command, [])
    assert result.exit_code == 0
    assert result.return_value == "default"
