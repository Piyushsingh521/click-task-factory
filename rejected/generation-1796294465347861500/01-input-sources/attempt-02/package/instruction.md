# Join values from multiple environment variables

Allow parameters configured with multiple environment variable names to combine their non-empty values using an explicit joiner, while preserving first-non-empty lookup by default.

## Locked Public API Contract

### click.Parameter and click.Option.__init__; also available through click.option(...)

Signature: Add the keyword parameter envvar_joiner: str | None = None.
Types: envvar_joiner is str or None. When set and envvar is a sequence of names, the value resolved from the environment is the non-empty values joined in sequence order using envvar_joiner literally.
Default behavior: None. With the default, multiple environment variable names retain the existing first-non-empty-value behavior. An empty string is a valid joiner.
Exceptions: Construction raises TypeError if envvar_joiner is neither str nor None. No exception is raised merely because envvar is a single name; in that case envvar_joiner has no effect.
Exit codes: Unchanged: successful command execution exits 0; Click command-line errors, including later conversion errors for the resolved value, exit 2.
--help behavior: Unchanged: --help exits 0 and does not display envvar_joiner.

## Requirements

- **REQ-1** Add envvar_joiner: str | None = None to click.Parameter and click.Option construction, and accept it through click.option(...). If omitted or None, resolution of envvar sequences remains unchanged: the first non-empty environment value in sequence order is used.
- **REQ-2** When envvar_joiner is a string and envvar is a sequence of names, resolve every name in sequence order, discard missing and empty-string values, and join the remaining values with envvar_joiner as a literal separator. If no values remain, resolve to None. Whitespace-only values are non-empty and are retained.
- **REQ-3** When envvar is a single string, resolve it using existing behavior; envvar_joiner does not alter that value. The joined result remains a raw string and proceeds through the parameter's existing type conversion and environment-variable splitting behavior.
- **REQ-4** Reject envvar_joiner values other than str or None with TypeError during parameter or option construction. CLI exit codes and --help behavior are unchanged: successful commands exit 0, Click command-line errors exit 2, and --help exits 0 without displaying envvar_joiner.
