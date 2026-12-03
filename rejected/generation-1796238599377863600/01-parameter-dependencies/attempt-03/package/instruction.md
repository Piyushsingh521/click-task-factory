# Option requires= co-presence dependency

Let an option declare that other named options must also be supplied whenever it is supplied, so a command rejects incomplete option combinations with a usage error before any callback runs. Existing behavior without the new keyword is unchanged.

## Locked Public API Contract

### src/click/decorators.py::option.option(*param_decls, cls=None, **attrs)

Signature: option(*param_decls: str, cls: type[Option] | None = None, **attrs: t.Any) -> t.Callable[[FC], FC]; the new keyword 'requires' is accepted inside **attrs and forwarded unchanged to Option.
Types: requires: Sequence[str] | None; each element is a str holding the Python parameter name (Option.name) of another parameter on the same command, not a flag such as '--other'.
Default behavior: requires defaults to None, meaning no dependency; all other attrs keep their existing defaults.
Exceptions: TypeError if requires is not None and is not a sequence of str, or if it is a str by itself; ValueError if any element is an empty string. No exception is raised at decoration time for names that do not yet exist on the command.
Exit codes: Not applicable at decoration time. Exit codes for the runtime rule are specified under Parameter.
--help behavior: Unchanged. The help page for the command does not list requires entries and the option's help text is not altered.

### src/click/core.py::Parameter.Parameter.requires

Signature: Parameter.requires: tuple[str, ...] (read-only attribute set from the requires keyword; empty tuple when none was given).
Types: tuple[str, ...]
Default behavior: () when requires is None.
Exceptions: Not applicable; the attribute is assigned during construction only.
Exit codes: Not applicable.
--help behavior: Unchanged.

### src/click/exceptions.py::MissingParameter.MissingParameter (raised for unmet requires)

Signature: MissingParameter(message=None, ctx=None, param=None, param_hint=None, param_type=None) as inherited from BadParameter/UsageError; this feature raises it with param_type='option' and param set to the dependent option.
Types: param_type: str; the dependent option is reported via param.
Default behavior: Inherited defaults; param_type is set explicitly to 'option'.
Exceptions: Raised as MissingParameter, a UsageError subclass, during command parsing.
Exit codes: Exit status 2 when running in standalone mode, as for any UsageError.
--help behavior: The error message is printed followed by the usage line and the 'Try ... --help' hint, as for existing usage errors; the command's --help output is unchanged.

### src/click/core.py::Context.invoke.Context.invoke (ordering guarantee)

Signature: Context.invoke(callback, /, *args, **kwargs) is unchanged in signature.
Types: Not applicable.
Default behavior: Not applicable.
Exceptions: If a dependency violation is detected, no callback is invoked and the MissingParameter from the requirement propagates.
Exit codes: Exit status 2 for a violation in standalone mode; unchanged for all other paths.
--help behavior: Unchanged.

## Requirements

- **REQ-1** Option(...) and option(...) accept an optional keyword 'requires' with default None. When None, the parameter has no dependencies and every existing behavior, including exit codes and help output, is unchanged.
- **REQ-2** requires must be None or a sequence of str of Python parameter names. A bare str value raises TypeError. Any non-str element raises TypeError. An empty-string element raises ValueError. These checks run at construction time.
- **REQ-3** An option counts as supplied when its value originates from the command line or from its envvar. A value that comes only from its default does not count as supplied, and the flag or value of a parameter that is not supplied imposes no requirement.
- **REQ-4** When a supplied option X has requires=[Y, ...], every named parameter Y must also be supplied, using the same definition as REQ-3, before any parameter callback or command callback runs.
- **REQ-5** If some name in X.requires does not refer to a supplied parameter, parsing fails with MissingParameter whose param is X's dependency target, whose param_type is 'option', and whose message names the missing target by its primary flag; the process exits with status 2 in standalone mode.
- **REQ-6** If a name in requires does not match any parameter of the command at invocation time, the command raises RuntimeError with a message naming the unknown parameter; this is a programming error, is not a usage error, and does not produce exit status 2 in standalone mode.
- **REQ-7** Dependencies are not transitive: if X requires Y and Y requires Z, supplying X without Z is reported against Z only when Y is also supplied; if Y is not supplied, X's requirement is reported against Y.
- **REQ-8** Multiple violations are reported as the first violation in the order of the command's params list; only one MissingParameter is raised per invocation.
- **REQ-9** Dependency checks run for both options and the default-free path; an argument cannot carry requires, and passing requires to argument() raises TypeError at construction.
- **REQ-10** The --help output of a command is unchanged by the presence of requires on any of its parameters.
- **REQ-11** Existing envvar resolution, including the baseline rule that Parameter.resolve_envvar_value returns the first non-empty value in list order, is unchanged; an envvar-sourced value counts as supplied under REQ-3.
- **REQ-12** The Parameter.requires attribute is read-only after construction; assigning to it raises AttributeError.
