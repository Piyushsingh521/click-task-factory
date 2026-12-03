# Option-to-option requires dependency

Let an option declare, via a new keyword argument, that other named parameters must also be supplied whenever it is supplied, so that a dependent combination is rejected with a standard usage error instead of being handled ad hoc in callbacks.

## Locked Public API Contract

### src/click/core.py::Option.__init__ keyword argument requires

Signature: requires: t.Sequence[str] | None = None (new keyword-only parameter appended to Option.__init__; all existing parameters unchanged)
Types: Sequence of str parameter names (the name is the Python identifier of another parameter, e.g. 'output_dir'), or None.
Default behavior: None. When None or an empty sequence, behavior is identical to the baseline: no dependency check is performed.
Exceptions: TypeError raised at Option construction if requires is not None and is not a sequence of str, or if it is a str (a bare string is rejected, not split into characters). Unknown names are not checked at construction; see REQ-4.
Exit codes: Not applicable at construction time. Violation at parse time follows REQ-3 (exit code 2 in standalone mode via UsageError subclass MissingParameter).
--help behavior: unchanged. The --help text produced for the option and the command is not modified by the presence of requires.

### src/click/decorators.py::option.option

Signature: (*param_decls: str, cls: type[Option] | None=None, **attrs: t.Any) -> Callable[[FC], FC]
Types: unchanged. requires is accepted through **attrs and forwarded unchanged to Option.
Default behavior: unchanged. requires defaults to None through Option.
Exceptions: Same as Option.__init__ for invalid requires values.
Exit codes: Not applicable.
--help behavior: unchanged.

### src/click/core.py::Parameter.value_is_missing / value source check used by dependency evaluation

Signature: Parameter-level behavior only; no new public method is added. A parameter counts as supplied when its recorded value source is COMMANDLINE or ENVIRONMENT; it does not count as supplied when the source is DEFAULT, DEFAULT_MAP, or PROMPT-free absence.
Types: Not applicable (no new public type).
Default behavior: Not applicable.
Exceptions: Not applicable.
Exit codes: Not applicable.
--help behavior: unchanged.

### src/click/exceptions.py::MissingParameter.MissingParameter (raised for dependency violations)

Signature: Constructor signature unchanged: MissingParameter(message=None, ctx=None, param=None, param_hint=None, param_type=None).
Types: param is the dependent option (the one carrying requires) that was supplied; param_type is 'option'.
Default behavior: unchanged.
Exceptions: Not applicable; this class is the raised exception.
Exit codes: Exit code 2 when the exception reaches the standalone command runner, as for any UsageError.
--help behavior: unchanged. The message names the missing options and the supplied option.

## Requirements

- **REQ-1** Option.__init__ accepts a keyword-only parameter requires with default None. When it is None or an empty sequence, the option's parsing, defaults, and error behavior are byte-for-byte identical to the baseline. The option() decorator signature is unchanged and forwards requires through **attrs.
- **REQ-2** If an option O declares requires=[N1, ..., Nk] and O is supplied (source COMMANDLINE or ENVIRONMENT) during command parsing, then every parameter Ni must also be supplied (source COMMANDLINE or ENVIRONMENT). A parameter whose value comes only from DEFAULT or DEFAULT_MAP does not satisfy a requirement. If O is not supplied, the requires list is not evaluated and no error is raised.
- **REQ-3** On the first violated requirement, parsing fails by raising MissingParameter with param set to O and param_type 'option'. The message lists every unsatisfied Ni in declaration order, in the form 'option --O requires: --N1, --N2' (using each parameter's primary opts). Standalone command execution exits with code 2 and writes the usage line and error message to stderr, as for any UsageError. Exit code 0 is never produced by a violation.
- **REQ-4** A name in requires that does not match any parameter on the command is not checked when the option is constructed. When such a name is encountered during parsing of a supplied O, a RuntimeError is raised with a message naming O and the unknown name. This is not a UsageError, so standalone execution does not produce exit code 2 for this case; it propagates as an uncaught exception.
- **REQ-5** Requires checks run after all parameter values are resolved (including envvar and default_map lookups) and before any callback of the command is invoked. A requirement satisfied only through an environment variable counts as supplied. Eager parameters and the command's callback are not invoked when a violation occurs.
- **REQ-6** Requires is a one-way relation. Declaring requires on O does not imply that a parameter in requires is itself constrained, and declaring requires on O does not change the behavior of the parameters named in it.
- **REQ-7** Invalid requires values (a bare str, a non-str element, or a non-sequence such as an int) raise TypeError at Option construction. No partial Option object is returned. The baseline behavior for all other Option keyword arguments is unchanged.
- **REQ-8** Argument objects do not accept requires. Passing requires to argument() or to Argument.__init__ raises TypeError at construction, consistent with the Option-only scope of this feature. Behavior of argument() for all other keywords is unchanged.
