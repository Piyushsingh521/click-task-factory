import inspect

import click
from click.testing import CliRunner


def test_help_sections_constructor_signature_and_default():
    parameters = inspect.signature(click.Command.__init__).parameters
    assert "help_sections" in parameters
    assert parameters["help_sections"].default == ()

    command = click.Command(
        "demo", help_sections=[("Details", "A custom section.")]
    )
    result = CliRunner().invoke(command, ["--help"])
    assert result.exit_code == 0
    assert "Details" in result.output
    assert "A custom section." in result.output


def test_group_accepts_help_sections():
    assert "help_sections" in inspect.signature(click.Command.__init__).parameters

    group = click.Group(
        "demo",
        commands={},
        help_sections=[("Group notes", "Notes for this group.")],
    )
    result = CliRunner().invoke(group, ["--help"])
    assert result.exit_code == 0
    assert "Group notes" in result.output
    assert "Notes for this group." in result.output


def test_help_sections_preserve_order_and_duplicates():
    assert "help_sections" in inspect.signature(click.Command.__init__).parameters

    command = click.Command(
        "demo",
        help_sections=[
            ("Repeated heading", "First body marker."),
            ("Repeated heading", "Second body marker."),
            ("Last heading", "Last body marker."),
        ],
    )
    result = CliRunner().invoke(command, ["--help"])
    assert result.exit_code == 0
    first_heading = result.output.index("Repeated heading")
    first_body = result.output.index("First body marker.")
    second_heading = result.output.index("Repeated heading", first_heading + 1)
    second_body = result.output.index("Second body marker.")
    last_heading = result.output.index("Last heading")
    last_body = result.output.index("Last body marker.")
    assert first_heading < first_body < second_heading < second_body < last_heading < last_body


def test_help_sections_follow_options_and_precede_epilog():
    assert "help_sections" in inspect.signature(click.Command.__init__).parameters

    command = click.Command(
        "demo",
        params=[click.Option(["--verbose"], help="Verbose option marker.")],
        help_sections=[("Custom heading", "Custom body marker.")],
        epilog="Final epilog marker.",
    )
    result = CliRunner().invoke(command, ["--help"])
    assert result.exit_code == 0
    options_position = result.output.index("Options:")
    custom_position = result.output.index("Custom heading")
    epilog_position = result.output.index("Final epilog marker.")
    assert options_position < custom_position < epilog_position
    assert "Verbose option marker." in result.output
    assert "Custom body marker." in result.output


def test_help_sections_render_without_user_options_arguments_or_epilog():
    assert "help_sections" in inspect.signature(click.Command.__init__).parameters

    command = click.Command(
        "demo", help_sections=[("Standalone heading", "Standalone body.")]
    )
    result = CliRunner().invoke(command, ["--help"])
    assert result.exit_code == 0
    assert "Standalone heading" in result.output
    assert "Standalone body." in result.output


def test_help_sections_wrap_at_active_help_width():
    assert "help_sections" in inspect.signature(click.Command.__init__).parameters

    body = "alpha beta gamma delta epsilon zeta eta theta"
    command = click.Command("demo", help_sections=[("Width notes", body)])
    runner = CliRunner()
    narrow = runner.invoke(
        command, ["--help"], prog_name="demo", terminal_width=30
    )
    wide = runner.invoke(
        command, ["--help"], prog_name="demo", terminal_width=80
    )
    assert narrow.exit_code == 0
    assert wide.exit_code == 0
    assert body not in narrow.output
    assert body in wide.output
    for word in body.split():
        assert word in narrow.output


def test_help_sections_empty_body_displays_heading_without_body_text():
    assert "help_sections" in inspect.signature(click.Command.__init__).parameters

    command = click.Command(
        "demo",
        help_sections=[
            ("Empty body heading", ""),
            ("Following heading", "Following body marker."),
        ],
    )
    result = CliRunner().invoke(command, ["--help"])
    assert result.exit_code == 0
    assert "Empty body heading" in result.output
    assert "Following heading" in result.output
    assert "Following body marker." in result.output
    assert "text-that-must-not-appear" not in result.output


def test_empty_help_sections_preserve_default_output():
    assert "help_sections" in inspect.signature(click.Command.__init__).parameters

    runner = CliRunner()
    omitted = runner.invoke(click.Command("demo", help="Ordinary help."), ["--help"], prog_name="demo")
    empty = runner.invoke(
        click.Command("demo", help="Ordinary help.", help_sections=()),
        ["--help"],
        prog_name="demo",
    )
    assert omitted.exit_code == 0
    assert empty.exit_code == 0
    assert empty.output == omitted.output


def test_help_sections_preserve_help_and_usage_error_statuses():
    assert "help_sections" in inspect.signature(click.Command.__init__).parameters

    command = click.Command(
        "demo",
        params=[click.Argument(["item"])],
        help_sections=[("Status notes", "Status body.")],
    )
    runner = CliRunner()
    help_result = runner.invoke(command, ["--help"])
    usage_result = runner.invoke(command, [])
    assert help_result.exit_code == 0
    assert "Status notes" in help_result.output
    assert usage_result.exit_code == 2


def test_help_sections_do_not_change_help_option_behavior():
    assert "help_sections" in inspect.signature(click.Command.__init__).parameters

    runner = CliRunner()
    command = click.Command(
        "demo", help_sections=[("Option check marker", "Extra help text.")]
    )
    help_result = runner.invoke(command, ["--help"])
    assert help_result.exit_code == 0
    assert "--help" in help_result.output
    assert "Show this message and exit." in help_result.output

    disabled = click.Command(
        "demo",
        add_help_option=False,
        help_sections=[("Disabled marker", "Not an option.")],
    )
    disabled_result = runner.invoke(disabled, ["--help"])
    assert disabled_result.exit_code == 2
    assert "Disabled marker" not in disabled_result.output


def test_legacy_help_output_without_custom_sections():
    command = click.Command("demo", help="Ordinary command help.")
    result = CliRunner().invoke(command, ["--help"])
    assert result.exit_code == 0
    assert "Ordinary command help." in result.output
    assert "--help" in result.output
