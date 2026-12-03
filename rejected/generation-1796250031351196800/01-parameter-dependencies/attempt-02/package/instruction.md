# Option parameter dependencies

Allow an option to declare other options that must also be supplied, with dependency checks based on parameter sources and clear CLI errors.

## Locked Public API Contract

### click.Option and click.option.requires

Signature: click.Option(..., requires: Sequence[str] = ()); click.option(*param_decls: str, cls: type[Option] | None = None, **attrs: Any) remains unchanged and forwards requires to the Option constructor.
Types: requires is a sequence of parameter names (the names exposed as callback keyword arguments). Each referenced parameter must be an Option on the same command.
Default behavior: The default is the empty tuple, which imposes no dependencies. A dependency is triggered when the declaring option's source is COMMANDLINE, ENVIRONMENT, or PROMPT. A dependency is satisfied when its source is COMMANDLINE, ENVIRONMENT, PROMPT, or DEFAULT_MAP; DEFAULT alone does not satisfy it. An option supplied with a value of None still counts as supplied when its source qualifies.
Exceptions: Option construction raises TypeError if requires is a string or contains a non-string entry, and ValueError if an entry is empty or duplicated. Command construction raises ValueError if a dependency names no parameter on that command, names an Argument, or names the declaring option itself. During command-line invocation, a missing dependency raises click.MissingParameter associated with the dependency parameter and the current context; its message is "Option '<dependent-name>' requires option '<dependency-name>'."
Exit codes: A dependency failure during CLI invocation is rendered as a Click error and exits with status 2. Successful invocation exits according to the command callback, unchanged.
--help behavior: The ordinary --help output is unchanged and exits with status 0. Displaying help does not evaluate dependencies.

## Requirements

- **REQ-1** An Option may declare one or more dependencies by parameter name through requires, including when configured through click.option. The default empty tuple preserves existing behavior for options without dependencies.
- **REQ-2** Validate dependency declarations when constructing the command: every name must identify a distinct Option on that same command. Reject malformed entries, duplicate names, unknown names, self-dependencies, and references to Arguments with the exceptions specified in the API contract.
- **REQ-3** After parameter values and sources are resolved, but before the command callback runs, check dependencies in declaration order. For each declaring option sourced from COMMANDLINE, ENVIRONMENT, or PROMPT, every listed dependency must be sourced from COMMANDLINE, ENVIRONMENT, PROMPT, or DEFAULT_MAP. A source of DEFAULT does not satisfy a dependency.
- **REQ-4** For the first unsatisfied dependency, abort invocation with click.MissingParameter associated with the missing dependency and the current context. Use the exact message "Option '<dependent-name>' requires option '<dependency-name>'." Do not invoke the callback.
- **REQ-5** Dependency failures in CLI use exit status 2. The standard --help behavior and output remain unchanged; help exits 0 without running dependency checks.
