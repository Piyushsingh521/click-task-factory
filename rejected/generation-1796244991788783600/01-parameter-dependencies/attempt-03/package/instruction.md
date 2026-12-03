# Conditional option requirements

Allow an option to declare other options that must also be supplied when it is explicitly activated, with deterministic validation before the command callback runs.

## Locked Public API Contract

### click.option.requires keyword

Signature: click.option(*param_decls: str, cls: type[Option] | None = None, requires: str | Sequence[str] = (), **attrs: Any) -> Callable[[FC], FC]
Types: requires is either one callback parameter name as a str or a sequence of callback parameter names. Each name must identify a different Option on the same command. A string is treated as one name, not as a sequence of characters.
Default behavior: requires defaults to (). Existing behavior is unchanged when requires is omitted or empty.
Exceptions: When the command is constructed, an unknown name, a name identifying an Argument rather than an Option, or a self-reference raises ValueError with message `requires for parameter '<trigger>' must name a different option on the same command: '<target>'`. A repeated target name raises ValueError with message `requires for parameter '<trigger>' contains duplicate option '<target>'`.
Exit codes: A missing required option during CLI invocation exits with code 2. Successful invocation and other exit codes are unchanged.
--help behavior: --help exits with code 0 and displays the existing help output unchanged; it does not check option requirements.

## Requirements

- **REQ-1** The requires keyword accepts one callback parameter name or a sequence of names. Names are resolved against Option parameters attached to the same command; names are not option flag spellings. An empty sequence declares no dependencies. Invalid names and duplicate names raise the ValueError exceptions and messages specified in the API contract.
- **REQ-2** A requiring option is activated only when its effective value is not None and its parameter source is COMMANDLINE, ENVIRONMENT, or PROMPT. Values sourced from DEFAULT or DEFAULT_MAP do not activate it. A required option is satisfied only when its effective value is not None and its source is COMMANDLINE, ENVIRONMENT, or PROMPT.
- **REQ-3** After parameter values and prompts have been resolved, but before the command callback runs, check active requiring options in command parameter declaration order and each option's requires names in their declared order. Stop at the first unsatisfied dependency.
- **REQ-4** For the first unsatisfied dependency, raise click.MissingParameter with the target Option as param, the current Context as ctx, param_type='option', and message `Option '<trigger-name>' requires option '<target-name>'.` The command callback is not invoked.
- **REQ-5** A CLI invocation that fails this dependency check renders the normal Click usage line followed by `Error: Option '<trigger-name>' requires option '<target-name>'.` and exits with code 2. Successful invocation behavior and exit codes are unchanged.
- **REQ-6** Displaying --help does not evaluate requires relationships, even if the invocation also supplies an option that would otherwise activate a dependency. Help output remains unchanged and exits with code 0.
