# Declare required companion parameters for an Option

Let an Option declare, by name, other parameters that must receive a non-default value whenever this Option is supplied on the command line, so that dependent-option misuse is reported as a usage error before the callback runs.

## Locked Public API Contract

### src/click/decorators.py.option

Signature: (*param_decls: str, cls: type[Option] | None=None, requires: str | cabc.Sequence[str] | None=None, **attrs: t.Any)
Types: requires: str | Sequence[str] | None; returns Callable[[FC], FC]; forwarded to Option as keyword 'requires'.
Default behavior: requires=None, meaning no dependency is declared and behavior is unchanged.
Exceptions: TypeError if requires is neither None, a str, nor a sequence of str. Other exceptions are unchanged.
Exit codes: Not applicable to the decorator itself; unchanged for the command run.
--help behavior: Unchanged. The help text does not list requires entries unless the help string is written by the author.

### src/click/core.py.Parameter

Signature: (..., requires: str | cabc.Sequence[str] | None = None, ...)
Types: requires: str | Sequence[str] | None; stored as a tuple[str, ...] attribute named requires.
Default behavior: requires=None is normalized to an empty tuple () and stores no dependency.
Exceptions: TypeError on invalid types as in option. ValueError if a name in requires equals the parameter's own name.
Exit codes: Not applicable.
--help behavior: Unchanged.

### src/click/core.py.Context.invoke

Signature: (self, callback: Command | t.Callable[..., V], /, *args: t.Any, **kwargs: t.Any)
Types: Unchanged signature and return type t.Any | V.
Default behavior: Unchanged.
Exceptions: Unchanged for direct callback invocation. Dependency validation runs only during command parsing, not during Context.invoke.
Exit codes: Unchanged.
--help behavior: Unchanged.

### src/click/exceptions.py.MissingParameter

Signature: (message: str | None = None, ctx: Context | None = None, param: Parameter | None = None, param_hint: str | None = None, param_type: str | None = None)
Types: Unchanged.
Default behavior: Unchanged.
Exceptions: Unchanged. Dependency violations are NOT raised as MissingParameter; they use UsageError (see REQ-3).
Exit codes: Unchanged.
--help behavior: Unchanged.

## Requirements

- **REQ-1** option(..., requires=...) and Parameter(..., requires=...) accept a single parameter name (str) or a sequence of parameter names; each name refers to the name attribute of another parameter on the same command. Defaults to None, which declares no dependency and leaves all existing behavior unchanged.
- **REQ-2** A dependency is considered satisfied when the named parameter's value came from the command line or from an environment variable or default source that is not the parameter's built-in default of None, False, or an empty tuple. A parameter that is absent or set only to its default does not satisfy a dependency.
- **REQ-3** When the dependent Option is supplied on the command line and any required parameter is unsatisfied, parsing fails with click.UsageError (a subclass of ClickException) whose message names the dependent option and lists every unsatisfied parameter name in declaration order. The command callback is not invoked. The process exits with code 2 when run through the standard main() path.
- **REQ-4** If the dependent Option is not supplied on the command line (its value comes only from its default), no dependency check is performed and no error is raised, regardless of requires contents.
- **REQ-5** A name in requires that does not match any parameter on the same command raises a RuntimeError during command setup or first parse, before any argument values are consumed. The message includes the dependent parameter name and the unknown name.
- **REQ-6** Dependencies are not transitive. Checking requires only verifies direct declared names; it does not follow chains of requires declarations.
- **REQ-7** Help output (--help) is unchanged by the presence of requires. No additional lines, usage fragments, or metavar text are added for dependencies.
- **REQ-8** Existing options and arguments that do not declare requires have unchanged parsing, defaults, error messages, and exit codes. Context.invoke behavior is unchanged and does not run dependency checks.
- **REQ-9** Dependency checks run after type conversion and before callbacks of any parameter are invoked, so a dependency failure takes precedence over callback side effects for that parameter.
