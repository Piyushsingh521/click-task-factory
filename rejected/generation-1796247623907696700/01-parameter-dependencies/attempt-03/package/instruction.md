# Require dependent parameters when a parameter is supplied

Allow a command parameter to declare other parameters that must also be supplied whenever it is supplied, with dependency validation after parameter resolution and before the command callback.

## Locked Public API Contract

### click.option.option

Signature: (*param_decls: str, cls: type[Option] | None = None, **attrs: Any); newly recognized keyword: requires: str | Sequence[str] = ()
Types: requires accepts one non-empty parameter name or a sequence of non-empty parameter names. Names refer to the exact, case-sensitive Parameter.name of another parameter on the same command.
Default behavior: requires defaults to (). The existing option decorator signature and behavior for other attributes are unchanged.
Exceptions: A requires value of an unsupported type, an empty name, a duplicate name, a self-reference, or a name that does not identify a parameter on the command raises ValueError when the command is constructed.
Exit codes: For a valid command, dependency validation failures are MissingParameter usage errors and produce CLI exit code 2. Successful invocation exit codes are unchanged.
--help behavior: --help exits 0 without dependency validation. Help output is unchanged and does not display requires relationships.

### click.argument.argument

Signature: (*param_decls: str, cls: type[Argument] | None = None, **attrs: Any); newly recognized keyword: requires: str | Sequence[str] = ()
Types: requires accepts one non-empty parameter name or a sequence of non-empty parameter names. Names refer to the exact, case-sensitive Parameter.name of another parameter on the same command.
Default behavior: requires defaults to (). The existing argument decorator signature and behavior for other attributes are unchanged.
Exceptions: A requires value of an unsupported type, an empty name, a duplicate name, a self-reference, or a name that does not identify a parameter on the command raises ValueError when the command is constructed.
Exit codes: For a valid command, dependency validation failures are MissingParameter usage errors and produce CLI exit code 2. Successful invocation exit codes are unchanged.
--help behavior: --help exits 0 without dependency validation. Help output is unchanged and does not display requires relationships.

## Requirements

- **REQ-1** When a parameter with requires is supplied, every named dependency must also have a resolved parameter source other than DEFAULT. COMMANDLINE, ENVIRONMENT, DEFAULT_MAP, and PROMPT sources count as supplied. A configured ordinary default alone does not count as supplying a dependency.
- **REQ-2** If one or more dependencies are missing, raise MissingParameter for the first missing dependency in the requiring parameter's requires order. Associate the exception with that dependency parameter so Click reports the missing option or argument using its normal parameter-specific usage-error format. Do not invoke the command callback after this error.
- **REQ-3** If the requiring parameter's source is DEFAULT, its requires relationships do not impose any dependency requirements. Parameters without requires retain their existing behavior.
- **REQ-4** Dependency names are resolved against the command's complete parameter list by exact Parameter.name. Unknown names, self-references, duplicate names in one requires value, empty names, and values outside the declared string-or-sequence type are rejected with ValueError during command construction; they are not reported as CLI usage errors.
- **REQ-5** Existing CLI exit behavior is otherwise unchanged: successful commands retain their callback's exit behavior, dependency omissions exit 2, and --help exits 0 without checking dependencies. Help text and parameter display are unchanged.
