import click
from click.testing import CliRunner


def test_help_all_traverses_commands_in_depth_first_registration_order():
    calls = []
    root = click.Group("root", help="Root group help.")

    @root.command(help="Alpha command help.")
    @click.option("--amount", help="Amount option help.")
    def alpha(amount=None):
        calls.append("alpha")

    nested = click.Group("nested", help="Nested group help.")
    root.add_command(nested)

    @nested.command(help="Leaf one help.")
    def leaf_one():
        calls.append("leaf_one")

    @nested.command(help="Leaf two help.")
    def leaf_two():
        calls.append("leaf_two")

    @root.command(help="Omega command help.")
    def omega():
        calls.append("omega")

    result = CliRunner().invoke(root, ["--help-all"], prog_name="root")

    assert result.exit_code == 0
    assert result.output.startswith("Usage: root")
    assert "Root group help." in result.output
    assert "Amount option help." in result.output
    assert "Nested group help." in result.output
    assert "Leaf one help." in result.output
    assert "Leaf two help." in result.output
    assert "Omega command help." in result.output
    headings = [
        "Command: root alpha",
        "Command: root nested",
        "Command: root nested leaf-one",
        "Command: root nested leaf-two",
        "Command: root omega",
    ]
    positions = [result.output.index(heading) for heading in headings]
    assert positions == sorted(positions)
    assert calls == []


def test_group_help_documents_help_all_without_listing_descendants():
    root = click.Group("root", help="Root group help.")
    root.add_command(click.Command("child", help="Child command help."))

    result = CliRunner().invoke(root, ["--help"], prog_name="root")

    assert result.exit_code == 0
    assert "--help-all" in result.output
    assert "Root group help." in result.output
    assert "Command: root child" not in result.output
    assert "Child command help." not in result.output


def test_help_all_availability_and_usage_errors():
    runner = CliRunner()
    enabled_group = click.Group("enabled")
    enabled_result = runner.invoke(enabled_group, ["--help-all"], prog_name="enabled")
    assert enabled_result.exit_code == 0

    disabled_group = click.Group("disabled", add_help_option=False)
    disabled_result = runner.invoke(disabled_group, ["--help-all"], prog_name="disabled")
    assert disabled_result.exit_code == 2
    assert "Error:" in disabled_result.output

    command = click.Command("plain")
    command_result = runner.invoke(command, ["--help-all"], prog_name="plain")
    assert command_result.exit_code == 2
    assert "Error:" in command_result.output


def test_format_help_all_writes_to_formatter_and_returns_none():
    assert hasattr(click.Group, "format_help_all")
    group = click.Group("root", help="Root group help.")
    group.add_command(click.Command("child", help="Child command help."))
    ctx = group.make_context("root", [])
    formatter = ctx.make_formatter()

    result = group.format_help_all(ctx, formatter)
    output = formatter.getvalue()

    assert result is None
    assert "Root group help." in output
    assert "Command: root child" in output
    assert "Child command help." in output


def test_help_all_propagates_descendant_help_exception_unchanged():
    marker = RuntimeError("descendant help failed")

    class RaisingCommand(click.Command):
        def format_help(self, ctx, formatter):
            raise marker

    root = click.Group("root")
    root.add_command(RaisingCommand("broken"))
    result = CliRunner().invoke(root, ["--help-all"], prog_name="root")

    assert result.exception is marker


def test_legacy_standalone_command_help_output():
    @click.command(help="A legacy standalone command.")
    def command():
        pass

    result = CliRunner().invoke(command, ["--help"], prog_name="legacy")

    assert result.exit_code == 0
    assert "Usage: legacy" in result.output
    assert "A legacy standalone command." in result.output


def test_legacy_command_missing_argument_shows_usage():
    @click.command()
    @click.argument("name")
    def command(name):
        pass

    result = CliRunner().invoke(command, [], prog_name="legacy")

    assert result.exit_code == 2
    assert "Usage: legacy" in result.output
    assert "Missing argument" in result.output
