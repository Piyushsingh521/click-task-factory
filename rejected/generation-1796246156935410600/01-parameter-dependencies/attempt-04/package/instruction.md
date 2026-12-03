# Option parameter dependencies

Allow an option to declare parameters that must also be supplied, and report conditional omissions as command usage errors.

## Locked Public API Contract

### click.option.requires

Signature: click.option(*param_decls: str, cls: type[Option] | None = None, requires: str | Sequence[str] = (), **attrs: Any) -> Callable[[FC], FC]
Types: requires is a string parameter name or a sequence of parameter-name strings. Each name refers to the target parameter's normalized Parameter.name, such as 'output_format' for --output-format.
Default behavior: The default is (). A string declares one dependency; a sequence declares dependencies in sequence order. An empty sequence declares none.
Exceptions: TypeError is raised for a value that is not a string or sequence of strings, for an empty name, for duplicate names, or when command construction finds a self-reference, an unknown name, or a name that does not identify exactly one parameter.
Exit codes: A dependency violation during CLI invocation is a UsageError and produces exit code 2. Successful invocation and all other exit codes are unchanged.
--help behavior: --help exits with code 0 and displays the existing help output unchanged. Dependency declarations are not added to help output, and dependencies are not checked when help is requested.

## Requirements

- **REQ-1** An option declared with requires must have every named dependency supplied for that option to be valid. An option with requires=() has no dependency checks.
- **REQ-2** A parameter counts as supplied when its ParameterSource is anything other than DEFAULT, including COMMANDLINE, ENVIRONMENT, DEFAULT_MAP, and PROMPT. A resolved value equal to the parameter's default still counts as supplied when its source is not DEFAULT.
- **REQ-3** Dependency validation occurs after parameter parsing and resolution and before the command callback. If an option counts as supplied but a dependency does not, invocation raises UsageError with the message `Option '<option-name>' requires parameter '<dependency-name>'.` For multiple missing dependencies, report the first missing name in the requires sequence. Existing required-parameter validation and its errors are unchanged.
- **REQ-4** Dependency declarations do not make the dependent option or its targets required when the declaring option is not supplied. Parameters without requires, including arguments, retain their existing behavior.
