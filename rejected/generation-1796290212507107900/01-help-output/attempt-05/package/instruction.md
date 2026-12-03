# Recursive Group Help

Let users inspect a Click group's registered commands and their nested commands from one help invocation, without executing command callbacks.

## Locked Public API Contract

### click.core.Group.format_help_all

Signature: (self, ctx: Context, formatter: HelpFormatter) -> None
Types: The method writes help text into the supplied HelpFormatter and returns None. It uses the existing help format for the group and each registered descendant command.
Default behavior: No parameter defaults. The generated --help-all option is available on Group instances when add_help_option is True; it is absent when add_help_option is False.
Exceptions: Exceptions raised while generating the group's or a descendant's help propagate unchanged. Command callbacks are not invoked.
Exit codes: Invoking --help-all exits with status 0 when help generation succeeds. A usage error, including use of --help-all on a non-Group command or on a Group with add_help_option=False, exits with status 2.
--help behavior: A Group's standard --help output remains the normal group help and documents --help-all. Invoking --help-all prints the group's normal help followed by each registered descendant's normal help, in depth-first registration order. Each descendant section is headed by Command: followed by its fully qualified command path. Existing --help behavior and output are otherwise unchanged.

## Requirements

- **REQ-1** When add_help_option is True, each Group accepts the generated --help-all flag as a help action. It prints the group's normal help followed by help for every registered descendant command, traversing nested groups depth first and preserving registration order among siblings.
- **REQ-2** The --help-all output uses each command's existing help formatting and locale behavior. It begins with the group's normal help; each descendant's help is preceded by a separate heading in the exact form Command: <fully qualified command path>. Help generation does not invoke command callbacks.
- **REQ-3** Group.format_help_all(self, ctx: Context, formatter: HelpFormatter) -> None writes the output described above into formatter and returns None. Exceptions raised while generating any included help propagate unchanged.
- **REQ-4** A successful --help-all invocation exits with status 0. A Group with add_help_option=False does not accept --help-all; a non-Group command does not accept it either. In either case, invoking the unavailable flag produces the standard Click usage error and exits with status 2. The existing --help action continues to exit with status 0 and otherwise retains its existing output and behavior.
