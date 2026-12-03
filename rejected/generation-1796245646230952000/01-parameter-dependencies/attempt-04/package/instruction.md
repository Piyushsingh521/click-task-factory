# Option parameter dependencies

Let an option declare other command parameters that must also be explicitly supplied, and report missing dependencies before the command callback runs.

## Locked Public API Contract

### click.option.requires

Signature: (*param_decls: str, cls: type[Option] | None = None, **attrs: t.Any)
Types: `requires` accepts a parameter name as a `str`, or an ordered `list[str]` or `tuple[str, ...]` of parameter names. Names match the normalized `Parameter.name` of another parameter on the same command. Every listed dependency is required.
Default behavior: Omitting `requires` is unchanged and imposes no dependency. An empty list or tuple also imposes no dependency. The existing decorator signature is unchanged; `requires` is accepted through `**attrs`.
Exceptions: When the command is constructed, a non-string value other than a list or tuple of strings raises `TypeError`. An unknown parameter name or a reference to the option itself raises `ValueError`. At invocation, a missing dependency raises `click.MissingParameter`; its parameter is the missing dependency, and its message is `Parameter '<dependent-name>' requires parameter '<required-name>'.`
Exit codes: When invoked through Click's CLI runner, a missing dependency exits with code 2 and the normal Click usage and error formatting. Successful invocations retain their existing exit codes.
--help behavior: Help output is unchanged: `requires` is not displayed as an option or metavar. Invoking the command's help option does not enforce dependencies.

## Requirements

- **REQ-1** An option may declare dependencies with `requires` as one parameter name or an ordered list or tuple of names. Each name must match another parameter's normalized `Parameter.name` on the same command; dependencies may refer to options or arguments. The existing `click.option` signature is unchanged, and `requires` is accepted through its `**attrs`.
- **REQ-2** A dependent option is active only when its parameter source is `COMMANDLINE`, `ENVIRONMENT`, or `PROMPT`. A dependency is satisfied only when its own source is one of those same values. Values supplied only by `DEFAULT` or `DEFAULT_MAP` neither activate a dependent option nor satisfy a dependency.
- **REQ-3** After parameter values and sources are resolved and before the command callback runs, each active option's dependencies are checked in command parameter order and, for each option, in the order listed in `requires`. The first unsatisfied dependency raises `click.MissingParameter` associated with the missing parameter, with the exact message `Parameter '<dependent-name>' requires parameter '<required-name>'.`
- **REQ-4** At command construction, `requires` values other than a string, list of strings, or tuple of strings raise `TypeError`; a name that does not match a command parameter, or that refers to the option declaring it, raises `ValueError`. Duplicate dependency names are treated as one dependency, retaining their first listed position.
- **REQ-5** For CLI invocation, a missing dependency exits with code 2 and uses Click's normal usage and error formatting for the specified `MissingParameter` message. With no missing dependency, exit behavior is unchanged. Help output is unchanged, does not display dependency declarations, and requesting help bypasses dependency validation.
