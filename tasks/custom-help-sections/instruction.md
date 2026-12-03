# Custom sections in command help

Allow commands and groups to include ordered, caller-defined sections in their `--help` output without changing help output for callers that do not configure them.

## Locked Public API Contract

### click.core.Command.__init__

Signature: Add keyword parameter `help_sections: Sequence[tuple[str, str]] = ()` to `Command.__init__`.
Types: `help_sections` is a sequence of `(heading, body)` pairs; both values are strings.
Default behavior: An empty sequence. With the default, no custom sections are added.
Exceptions: No new exceptions are raised for values matching the declared types. Behavior for values outside the declared types is unspecified.
Exit codes: Unchanged: successful `--help` exits with status 0; usage errors retain their existing exit status.
--help behavior: Each configured pair adds a section to help output. Sections appear in sequence order after the options section and before the epilog. The heading is displayed as the section heading; the body is displayed as help text and wraps to the active help width. Duplicate headings are allowed. An empty body displays the heading without body text.

## Requirements

- **REQ-1** `Command` and its subclasses accept the `help_sections` keyword parameter with the signature, type, and default stated in the public API.
- **REQ-2** For each configured `(heading, body)` pair, help output contains the heading followed by its body, preserving the configured order and preserving duplicate headings.
- **REQ-3** Custom sections appear after options and before the command epilog. If there are no options, arguments, or epilog, configured sections still appear in help output.
- **REQ-4** Each body wraps according to the active help formatter width. An empty body produces a heading without body text.
- **REQ-5** When `help_sections` is empty or omitted, help output is unchanged from the baseline.
- **REQ-6** The behavior and exit status of `--help` remain unchanged apart from the added sections: successful help exits with status 0, and existing usage-error exit statuses are unchanged.
- **REQ-7** `--help` option availability, spelling, and help text are unchanged. When help is disabled, this feature does not add a help option.
