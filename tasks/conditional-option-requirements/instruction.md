# Conditional option requirements

Allow an option to declare other parameters that must also be supplied when that option is supplied, while preserving existing behavior for options without dependencies.

## Locked Public API Contract

### click.option.requires

Signature: click.option(*param_decls: str, cls: type[Option] | None = None, **attrs: t.Any); recognized keyword: requires: str | Sequence[str] | None = None
Types: A string names one required parameter; a sequence of strings names multiple required parameters; None means no dependencies. Names refer to parameter names on the same command.
Default behavior: None. A string is treated as a one-element sequence. An empty sequence means no dependencies.
Exceptions: A non-string sequence containing a non-string member raises TypeError. An empty name raises ValueError. A dependency name that does not identify exactly one parameter on the same command raises TypeError when the command is constructed.
Exit codes: A dependency violation during CLI invocation exits with status 2. Successful invocation and --help exit with status 0. Other exit codes are unchanged.
--help behavior: No new CLI flags are added. --help output is unchanged and does not display dependency metadata.

## Requirements

- **REQ-1** An option may declare requires as a string or a sequence of parameter-name strings. The declaration applies to that option on its command; it does not implicitly apply to other commands.
- **REQ-2** A declaring option activates its requirements when its resolved value was supplied from the command line, an environment variable, or a prompt. A value supplied only by a parameter default does not activate requirements. A required parameter satisfies a dependency only when its resolved value is not None and its value source is not the default.
- **REQ-3** For each activated option, every named dependency must be satisfied. If more than one dependency is missing, report the first missing dependency in the order declared; if multiple declaring options activate, check them in command parameter order.
- **REQ-4** A missing dependency raises click.MissingParameter with the missing parameter as its param and the current command context as its ctx. Its message is "'<missing-name>' is required when '<declaring-name>' is provided.", using parameter names rather than option spellings.
- **REQ-5** For CLI invocation, a dependency violation is rendered as a Click usage error and exits with status 2. Successful invocation exits with status 0. These behaviors do not change other CLI exit codes.
- **REQ-6** The --help behavior is unchanged: it exits with status 0, displays no dependency-specific text, and does not enforce dependencies.
