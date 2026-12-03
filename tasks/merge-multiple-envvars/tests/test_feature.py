import inspect

import click
from click.testing import CliRunner


def test_envvar_merge_constructor_signature():
    assert "envvar_merge" in inspect.signature(click.Option.__init__).parameters
    parameter = inspect.signature(click.Option.__init__).parameters["envvar_merge"]
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
    assert parameter.default is False


def test_envvar_merge_requires_multiple():
    assert "envvar_merge" in inspect.signature(click.Option.__init__).parameters
    try:
        click.Option(["--item"], envvar_merge=True)
    except ValueError as exc:
        assert str(exc) == "envvar_merge requires multiple=True"
    else:
        raise AssertionError("envvar_merge=True must require multiple=True")


def test_envvar_merge_collects_nonempty_values_in_order():
    assert "envvar_merge" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option(
        "--item",
        multiple=True,
        type=int,
        envvar=["FIRST", "EMPTY", "LAST", "UNSET"],
        envvar_merge=True,
    )
    @click.pass_context
    def cli(ctx, item):
        click.echo(f"{item!r}|{ctx.get_parameter_source('item').name}")

    result = CliRunner().invoke(
        cli,
        [],
        env={"FIRST": "1 2", "EMPTY": "", "LAST": "2 3"},
    )
    assert result.exit_code == 0
    assert result.output == "(1, 2, 2, 3)|ENVIRONMENT\n"


def test_envvar_merge_empty_sources_fall_back_and_whitespace_is_environment():
    assert "envvar_merge" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option(
        "--item",
        multiple=True,
        default=("default",),
        envvar=["FIRST", "SECOND"],
        envvar_merge=True,
    )
    @click.pass_context
    def cli(ctx, item):
        click.echo(f"{item!r}|{ctx.get_parameter_source('item').name}")

    runner = CliRunner()
    fallback = runner.invoke(
        cli,
        [],
        env={"FIRST": "", "SECOND": ""},
        default_map={"item": ("mapped",)},
    )
    assert fallback.exit_code == 0
    assert fallback.output == "('mapped',)|DEFAULT_MAP\n"

    empty_tokens = runner.invoke(cli, [], env={"FIRST": "   ", "SECOND": ""})
    assert empty_tokens.exit_code == 0
    assert empty_tokens.output == "()|ENVIRONMENT\n"


def test_legacy_envvar_sequence_uses_first_nonempty_value():
    @click.command()
    @click.option("--item", multiple=True, envvar=["FIRST", "SECOND", "THIRD"])
    def cli(item):
        click.echo(repr(item))

    result = CliRunner().invoke(
        cli,
        [],
        env={"FIRST": "", "SECOND": "one two", "THIRD": "three"},
    )
    assert result.exit_code == 0
    assert result.output == "('one', 'two')\n"


def test_envvar_merge_false_preserves_first_nonempty_behavior():
    assert "envvar_merge" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option(
        "--item",
        multiple=True,
        envvar=["FIRST", "SECOND"],
        envvar_merge=False,
    )
    def cli(item):
        click.echo(repr(item))

    result = CliRunner().invoke(cli, [], env={"FIRST": "one", "SECOND": "two"})
    assert result.exit_code == 0
    assert result.output == "('one',)\n"


def test_envvar_merge_conversion_errors_and_help_are_unchanged():
    assert "envvar_merge" in inspect.signature(click.Option.__init__).parameters

    @click.command()
    @click.option(
        "--item", multiple=True, type=int, envvar=["FIRST", "SECOND"], envvar_merge=True
    )
    def merged(item):
        click.echo(repr(item))

    @click.command()
    @click.option(
        "--item", multiple=True, type=int, envvar=["FIRST", "SECOND"], envvar_merge=False
    )
    def unmerged(item):
        click.echo(repr(item))

    runner = CliRunner()
    invalid = runner.invoke(merged, [], env={"FIRST": "1", "SECOND": "bad"})
    assert invalid.exit_code == 2
    assert "Invalid value for '--item'" in invalid.output

    merged_help = runner.invoke(merged, ["--help"], prog_name="sample")
    unmerged_help = runner.invoke(unmerged, ["--help"], prog_name="sample")
    assert merged_help.exit_code == 0
    assert unmerged_help.exit_code == 0
    assert merged_help.output == unmerged_help.output
    assert "envvar_merge" not in merged_help.output
