# Declarative requires= dependency between options

Let an Option declare that it may only be supplied when other named parameters are also supplied, and reject the invocation with a usage error that names the missing parameter. Today this check must be written by hand in a callback; the new keyword makes it declarative and consistent across commands. Existing envvar resolution (Parameter.resolve_envvar_value returns the first non-empty environment variable in list order) and all other parameter behavior stay unchanged.

## Locked Public API Contract

### click.Option.requires

Signature: Option.__init__(..., requires: t.Sequence[str] | None = None, ...)
Types: requires: Sequence[str] | None. Each item is the name (Parameter.name) of another parameter on the same command. Strings only; non-string items are not accepted.
Default behavior: None. When None or an empty sequence, no dependency is enforced and behavior is unchanged.
Exceptions: Raises TypeError at Option construction if requires is not None and is not a sequence of str. Raises ValueError at command construction time if a listed name does not match any parameter name on the same command. During parsing, raises click.exceptions.MissingParameter with param_type='option' and param set to this Option when the dependency condition is violated.
Exit codes: When the command is run in standalone mode and the violation is raised, the process exits with code 2 (the usage-error code). Exit codes for successful invocations are unchanged.
--help behavior: Unchanged. The requires value is not rendered in --help output; the option's help text and usage line are exactly as they are without requires.

### click.Option.requires (condition on satisfaction)

Signature: Not applicable as a separate callable; governs Option.__init__ requires handling during parsing.
Types: A dependent parameter is 'supplied' when its ParameterSource is COMMANDLINE or ENVIRONMENT. ParameterSource.DEFAULT and DEFAULT_MAP do not count as supplied.
Default behavior: Not applicable.
Exceptions: MissingParameter as above.
Exit codes: 2 in standalone mode.
--help behavior: Unchanged.

### click.decorators.option.requires keyword forwarding

Signature: option(*param_decls: str, cls: type[Option] | None = None, **attrs: t.Any) -> Callable[[FC], FC]
Types: Unchanged signature. requires is forwarded through **attrs to Option.
Default behavior: Unchanged. Omitting requires is equivalent to requires=None.
Exceptions: Same as Option.requires.
Exit codes: Same as Option.requires.
--help behavior: Unchanged.

### click.decorators.argument.requires

Signature: argument(*param_decls: str, cls: type[Argument] | None = None, **attrs: t.Any) -> Callable[[FC], FC]
Types: Not applicable. Argument does not accept requires; passing it raises TypeError from Argument.__init__ as an unexpected keyword.
Default behavior: Not applicable.
Exceptions: TypeError for requires on Argument.
Exit codes: Not applicable.
--help behavior: Unchanged.

### click.core.Parameter.requires

Signature: Not applicable. Base Parameter is unchanged; the keyword is defined only on Option.
Types: Not applicable.
Default behavior: Not applicable.
Exceptions: Not applicable.
Exit codes: Unchanged.
--help behavior: Unchanged.

### click.exceptions.MissingParameter.param_type

Signature: MissingParameter(message: str | None = None, ctx: Context | None = None, param: Parameter | None = None, param_type: str | None = None)
Types: param_type is 'option' for dependency violations. Other values are unchanged.
Default behavior: Unchanged.
Exceptions: Not applicable; this class is the raised exception.
Exit codes: 2 in standalone mode.
--help behavior: Unchanged.

### click.core.Context.invoke.callback invocation

Signature: Context.invoke(self, callback, /, *args, **kwargs)
Types: Unchanged.
Default behavior: Unchanged.
Exceptions: Unchanged. The command callback is not invoked when a dependency violation is raised during parsing.
Exit codes: Unchanged for successful runs.
--help behavior: Unchanged.

### click.parser._OptionParser.parse_args

Signature: Not applicable. Parsing is unchanged; dependency checks run after parsing completes.
Types: Not applicable.
Default behavior: Not applicable.
Exceptions: Not applicable.
Exit codes: Unchanged.
--help behavior: Unchanged.

## Requirements

- **REQ-1** Option accepts a keyword argument requires: Sequence[str] | None, defaulting to None. With None or an empty sequence, behavior is identical to the baseline for all invocations.
- **REQ-2** Each entry in requires must be a str naming another parameter on the same command. A non-str entry or a non-sequence value raises TypeError at Option construction.
- **REQ-3** A name in requires that does not match any parameter name on the owning command raises ValueError when the command is constructed.
- **REQ-4** A parameter counts as supplied when its value source is COMMANDLINE or ENVIRONMENT. Values from DEFAULT or DEFAULT_MAP do not count as supplied.
- **REQ-5** If the dependent Option is supplied and any listed parameter is not supplied, parsing fails with click.exceptions.MissingParameter whose param is the dependent Option and whose param_type is 'option'.
- **REQ-6** The dependency check runs after all parameters have been parsed and before the command callback is invoked; the command callback is not called when REQ-5 applies.
- **REQ-7** When the dependent Option is not supplied, listed parameters may be supplied or omitted; no error is raised.
- **REQ-8** Exit code is 2 when the MissingParameter from REQ-5 reaches standalone-mode handling. Exit code 0 is unchanged for valid invocations.
- **REQ-9** --help output is unchanged; requires does not add text to the option help, usage line, or metavar.
- **REQ-10** The argument decorator and Argument class do not accept requires; passing it raises TypeError. The option decorator forwards requires unchanged to Option.
- **REQ-11** Existing envvar resolution through Parameter.resolve_envvar_value is unchanged: for an envvar list, the first non-empty environment variable in list order is used, and an environment-supplied value counts as supplied per REQ-4.
