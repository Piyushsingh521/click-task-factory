# Required parameter dependencies

Allow an argument or option to declare other parameters that must be explicitly supplied whenever it is explicitly supplied, with deterministic validation before the command callback runs.

## Locked Public API Contract

### click.option.requires

Signature: (*param_decls: str, cls: type[Option] | None = None, requires: Sequence[str] = (), **attrs: Any)
Types: requires is a sequence of non-empty parameter-name strings. Names use Click's normalized parameter names and refer to parameters on the same command.
Default behavior: The default is the empty tuple, meaning the option has no dependencies. The sequence is stored as an immutable tuple.
Exceptions: Raises ValueError if requires is a string rather than a sequence of names, contains an empty or duplicate name, or names the option itself. A reference that does not resolve to exactly one parameter on the command raises ValueError when the command is constructed.
Exit codes: Not applicable to the decorator API. When a CLI invocation violates a declared dependency, it exits with status 2. Successful invocation and --help exit codes are unchanged.
--help behavior: Unchanged: dependency declarations do not add help text or alter generated usage. --help exits with status 0 without checking dependencies.

### click.argument.requires

Signature: (*param_decls: str, cls: type[Argument] | None = None, requires: Sequence[str] = (), **attrs: Any)
Types: requires is a sequence of non-empty parameter-name strings. Names use Click's normalized parameter names and refer to parameters on the same command.
Default behavior: The default is the empty tuple, meaning the argument has no dependencies. The sequence is stored as an immutable tuple.
Exceptions: Raises ValueError if requires is a string rather than a sequence of names, contains an empty or duplicate name, or names the argument itself. A reference that does not resolve to exactly one parameter on the command raises ValueError when the command is constructed.
Exit codes: Not applicable to the decorator API. When a CLI invocation violates a declared dependency, it exits with status 2. Successful invocation and --help exit codes are unchanged.
--help behavior: Unchanged: dependency declarations do not add help text or alter generated usage. --help exits with status 0 without checking dependencies.

## Requirements

- **REQ-1** The requires keyword is supported on arguments and options. Each listed name identifies one other parameter on the same command; every listed parameter is required when its declaring parameter is explicitly supplied.
- **REQ-2** A declaring parameter is explicitly supplied when its parameter source is COMMANDLINE, ENVIRONMENT, PROMPT, or DEFAULT_MAP. A source of DEFAULT does not activate dependencies, even when the default value is non-None. Presence is determined by source, so an explicitly supplied empty string or false value still activates dependencies.
- **REQ-3** A dependency is satisfied when its target parameter has an explicitly supplied source under REQ-2. Parameters with expose_value=False remain eligible as dependency targets. Parameters without requires retain their existing behavior.
- **REQ-4** After parameter values and sources have been resolved and before the command callback runs, validate dependencies in command parameter order and, for each declaring parameter, in its requires declaration order. On the first unsatisfied dependency, raise click.MissingParameter for the missing target with the message "Missing required parameter '<target>' for '<declaring parameter>'."; do not run the command callback.
- **REQ-5** Unknown or ambiguous dependency names are rejected with ValueError during command construction. Dependency names must be non-empty, unique within requires, and different from the declaring parameter's normalized name; cycles between otherwise valid parameters are allowed.
- **REQ-6** CLI dependency failures use Click's normal error rendering and exit with status 2. Existing exit codes for successful invocations and unrelated errors are unchanged. Eager --help bypasses dependency validation, exits with status 0, and leaves help output unchanged.
