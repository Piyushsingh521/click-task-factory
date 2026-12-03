# Option-level requires dependencies between parameters

Allow an option to declare, by parameter name, other parameters that must also carry a supplied (non-default) value whenever that option is supplied, and reject the invocation with a usage error when a declared dependency is missing.

## Locked Public API Contract

### src/click/core.py::Parameter.Option.__init__ keyword 'requires'

Signature: requires: t.Sequence[str] | None = None (keyword-only addition to Option.__init__; no change to Argument or Parameter.__init__)
Types: Sequence of str parameter names, or None. A bare str is not accepted.
Default behavior: None, meaning no dependencies. Behavior is unchanged when the default is used.
Exceptions: TypeError is raised at Option construction if requires is a str, bytes, or contains any non-str element. Unknown names are not checked at construction. UsageError is raised at invocation as described in REQ-4 and REQ-6.
Exit codes: Unchanged for successful invocations (0). A dependency violation exits with code 2 through the standard UsageError handling.
--help behavior: Unchanged. The requires setting does not alter --help output, usage line, or option listing.

### src/click/decorators.py::option.option

Signature: (*param_decls: str, cls: type[Option] | None=None, **attrs: t.Any)
Types: Unchanged. requires is accepted through **attrs and forwarded unchanged to Option.
Default behavior: Unchanged. Omitting requires is equivalent to requires=None.
Exceptions: Same TypeError rules as Option.__init__ for invalid requires values.
Exit codes: Unchanged.
--help behavior: Unchanged.

### src/click/decorators.py::argument.argument

Signature: (*param_decls: str, cls: type[Argument] | None=None, **attrs: t.Any)
Types: Unchanged. requires is not a supported Argument keyword.
Default behavior: Not applicable. Arguments have no requires default.
Exceptions: Passing requires to argument() is not applicable to the new behavior; existing unknown-keyword handling of Argument is unchanged.
Exit codes: Unchanged.
--help behavior: Unchanged.

### src/click/core.py::Context.invoke.Context.invoke

Signature: (self, callback: Command | t.Callable[..., V], /, *args: t.Any, **kwargs: t.Any)
Types: Unchanged.
Default behavior: Unchanged.
Exceptions: Unchanged. Dependency checks run during command parsing and are not performed by Context.invoke.
Exit codes: Unchanged.
--help behavior: Unchanged.

### src/click/exceptions.py::MissingParameter.MissingParameter

Signature: Unchanged.
Types: Unchanged. MissingParameter is not raised by the requires check.
Default behavior: Not applicable.
Exceptions: Not applicable. The requires violation raises UsageError, not MissingParameter.
Exit codes: Unchanged.
--help behavior: Unchanged.

## Requirements

- **REQ-1** Option accepts a keyword-only 'requires' argument defaulting to None. Argument does not accept it as a supported keyword. The argument() and option() decorators forward it unchanged.
- **REQ-2** requires values are Parameter.name strings (for example 'output_dir'), not flag spellings such as '--output-dir'. Passing a single str, bytes, or a sequence containing non-str items raises TypeError at Option construction.
- **REQ-3** An option counts as supplied only when its value source is COMMANDLINE or ENVIRONMENT. Values taken from DEFAULT do not trigger any dependency check. When requires is None or empty, behavior is unchanged.
- **REQ-4** When a supplied option declares requires, each named parameter must have a value source of COMMANDLINE or ENVIRONMENT. A named parameter whose value source is DEFAULT is treated as missing. If any named parameter is missing, UsageError is raised with the message "Option '<opt>' requires '<dep>'.", where <opt> is the first flag of the supplied option and <dep> is the first flag of the missing parameter, or its name if it has no flags.
- **REQ-5** The dependency check runs after all parameters have been processed and before the command callback or any non-eager callback is invoked. Eager parameter callbacks that already ran are not rolled back.
- **REQ-6** If a name in requires does not match any parameter of the command at invocation time, RuntimeError is raised with a message naming the unknown parameter and the option that declared it. This is checked only when the option is supplied.
- **REQ-7** When several dependencies of one supplied option are missing, the first missing name in the order given in requires is reported. Only one UsageError is raised per invocation.
- **REQ-8** Dependencies are not transitive. If option A requires B and B requires C, supplying A checks only B. C is checked only when B is supplied.
- **REQ-9** Exit behavior: a UsageError from this check is handled by the existing usage error path, printing the usage line and error to stderr and exiting with code 2. Successful invocations still exit with code 0. The RuntimeError in REQ-6 is not converted to an exit code and propagates as an uncaught exception.
- **REQ-10** --help output is unchanged for all commands, including options that declare requires. The requires values are not shown in help text, and the usage line is unchanged.
