# Conditional parameter requirements

Allow a command parameter to be required only when another parameter on the same command was supplied, with conditional requirements enforced consistently during normal command invocation.

## Locked Public API Contract

### click.option.required_if

Signature: (*param_decls: str, cls: type[Option] | None = None, required_if: str | Sequence[str] | None = None, **attrs: t.Any)
Types: The new keyword-only `required_if` argument accepts a parameter name (`str`), a sequence of parameter names (`Sequence[str]`), or `None`. Names refer to the normalized `name` of another parameter on the same command.
Default behavior: `required_if` defaults to `None`, meaning the option has no conditional requirement. A string is treated as one name; a sequence is treated as the listed names, with duplicate names having no additional effect. The option is required when at least one named parameter was supplied.
Exceptions: A non-string, non-sequence value, or a sequence containing a non-string name raises `TypeError`. An empty name or a name that does not identify another parameter on the same command raises `ValueError` when the command parameters are assembled. A conditional requirement that is unmet raises `click.MissingParameter` for the dependent option during normal command invocation.
Exit codes: No new exit code is introduced. An unmet conditional requirement during CLI invocation exits with code 2, and the command callback is not called. Python API calls that encounter the documented `TypeError` or `ValueError` raise that exception; no CLI exit code applies unless the exception occurs during CLI startup.
--help behavior: For a valid command, `--help` exits with code 0 and does not enforce conditional requirements. Help output is unchanged and does not display conditional requirement relationships.

### click.argument.required_if

Signature: (*param_decls: str, cls: type[Argument] | None = None, required_if: str | Sequence[str] | None = None, **attrs: t.Any)
Types: The new keyword-only `required_if` argument accepts a parameter name (`str`), a sequence of parameter names (`Sequence[str]`), or `None`. Names refer to the normalized `name` of another parameter on the same command.
Default behavior: `required_if` defaults to `None`, meaning the argument has no conditional requirement. A string is treated as one name; a sequence is treated as the listed names, with duplicate names having no additional effect. The argument is required when at least one named parameter was supplied.
Exceptions: A non-string, non-sequence value, or a sequence containing a non-string name raises `TypeError`. An empty name or a name that does not identify another parameter on the same command raises `ValueError` when the command parameters are assembled. A conditional requirement that is unmet raises `click.MissingParameter` for the dependent argument during normal command invocation.
Exit codes: No new exit code is introduced. An unmet conditional requirement during CLI invocation exits with code 2, and the command callback is not called. Python API calls that encounter the documented `TypeError` or `ValueError` raise that exception; no CLI exit code applies unless the exception occurs during CLI startup.
--help behavior: For a valid command, `--help` exits with code 0 and does not enforce conditional requirements. Help output is unchanged and does not display conditional requirement relationships.

## Requirements

- **REQ-1** A parameter with `required_if` is conditionally required if any named trigger parameter has a parameter source other than `DEFAULT`. Sources such as command line, environment, prompt, and default map count as supplied. A value obtained only from the dependent parameter's ordinary default does not satisfy the conditional requirement.
- **REQ-2** The conditional check applies to parameters on the same command only. A parameter cannot name itself as a trigger. References are resolved against normalized parameter names; unknown names and self-references raise `ValueError` when the command parameters are assembled.
- **REQ-3** During normal command invocation, after parameter values have been resolved, an unmet conditional requirement raises `click.MissingParameter` associated with the dependent parameter. The exception identifies that parameter using Click's standard missing-parameter information, and the command callback is not invoked.
- **REQ-4** When multiple trigger names are listed, supplying any one of them is sufficient to activate the conditional requirement. Conditional requirements do not recursively count a parameter as supplied merely because that parameter is itself required by another parameter.
- **REQ-5** Conditional requirements do not alter ordinary parameter behavior when none of their triggers was supplied. Existing parameter defaults, ordinary `required` handling, and `envvar` resolution semantics are unchanged.
- **REQ-6** For valid command definitions, requesting `--help` does not resolve or enforce conditional requirements; help exits with code 0 and its contents are unchanged. A missing conditionally required parameter during ordinary CLI invocation uses Click's existing usage-error exit code 2.
