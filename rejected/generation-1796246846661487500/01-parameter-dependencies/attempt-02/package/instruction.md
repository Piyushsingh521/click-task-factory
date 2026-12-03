# Conditional parameter requirements

Allow a parameter to declare other parameters that must also be explicitly supplied when it is supplied, while preserving existing parameter parsing and help behavior.

## Locked Public API Contract

### click.option and click.argument.requires

Signature: click.option(*param_decls: str, cls: type[Option] | None = None, **attrs: t.Any) and click.argument(*param_decls: str, cls: type[Argument] | None = None, **attrs: t.Any); each accepts the additional keyword requires.
Types: requires is a string or a non-string sequence of strings. Each string names a command parameter by its callback parameter name.
Default behavior: requires defaults to (). A string is treated as a one-element sequence; an empty sequence declares no dependencies.
Exceptions: A non-string value that is not a sequence of strings, or a sequence containing a non-string or empty name, raises TypeError when the parameter is constructed. A name that does not identify another parameter on the command, or that identifies the declaring parameter itself, raises ValueError when the command is constructed.
Exit codes: A dependency violation during command-line invocation is reported as a Click usage error and exits with status 2. Successful --help exits with status 0. Other exit codes are unchanged.
--help behavior: For valid declarations, generated help text is unchanged and does not display dependency relationships. Requesting --help does not enforce runtime dependencies. Invalid declarations still raise the construction-time exceptions described above.

## Requirements

- **REQ-1** A parameter declared with requires is activated when its ParameterSource is anything other than DEFAULT. This includes values supplied on the command line, through an environment variable, through a default map, or through a prompt. A value supplied only by the parameter's ordinary default does not activate its dependencies.
- **REQ-2** For each activated parameter, every named dependency is satisfied only when that dependency's ParameterSource is anything other than DEFAULT. A dependency's ordinary default does not satisfy the requirement. Check each declaration independently; dependency relationships do not imply transitive requirements.
- **REQ-3** If an activated parameter has an unsatisfied dependency, command-line invocation raises click.MissingParameter associated with the missing dependency. Its message is exactly: "Parameter '<missing-name>' is required when '<dependent-name>' is provided." If multiple violations exist, report the first one in command parameter declaration order, checking each parameter's dependencies in their declared order.
- **REQ-4** A dependency violation shown by Click's command-line interface is rendered as a usage error with the message from REQ-3 and exits with status 2. Direct invocation propagates click.MissingParameter. Without a dependency violation, command behavior and exit codes are unchanged.
- **REQ-5** For valid dependency declarations, --help succeeds with exit status 0 and bypasses runtime dependency checks. Help output is unchanged; dependencies are not added to usage text or parameter help.
