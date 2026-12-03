# Declare required co-supplied parameters on an option

Allow an option to declare, by parameter name, other parameters of the same command that must also be supplied whenever that option is supplied on the command line, so that a usage error is raised before the command callback runs when a declared companion is missing.

## Locked Public API Contract

### src/click/core.py::Option.requires

Signature: Option.__init__(self, ..., requires: t.Sequence[str] | None = None, ...) -> None; new keyword-only-compatible attribute 'requires' stored as tuple[str, ...]
Types: requires: Sequence[str] | None; stored attribute type tuple[str, ...]; each element is a non-empty str equal to the name (dest) of another Parameter on the same Command
Default behavior: None, which stores an empty tuple; no dependency is enforced when unset or empty
Exceptions: TypeError raised at Option construction if requires is not None and is a str, is not iterable of str, or contains an empty string. RuntimeError raised during parsing if an element names no parameter of the owning command. MissingParameter (a UsageError subclass) raised during parsing when this option is supplied on the command line and a named companion is not supplied (see REQ-2).
Exit codes: Unchanged for successful parses (exit 0 when the callback returns normally). When MissingParameter is raised, the standard usage-error path applies and the process exits with status 2 under standalone mode. Behavior is otherwise unchanged.
--help behavior: Unchanged: --help output does not list the requires declaration and its text is not altered for this option.

### src/click/decorators.py::option.requires

Signature: option(*param_decls: str, cls: type[Option] | None=None, requires: t.Sequence[str] | None = None, **attrs: t.Any) -> Callable[[FC], FC]; the 'requires' keyword is forwarded to Option unchanged
Types: requires: Sequence[str] | None
Default behavior: None, identical to Option.requires
Exceptions: Same as Option.__init__ for requires; all other keyword arguments are unchanged.
Exit codes: Not applicable; decorator attaches a parameter and does not exit.
--help behavior: Unchanged.

### src/click/core.py::Parameter.requires

Signature: Parameter has no new method; the requires attribute is only defined on Option and is not applicable to Argument
Types: Not applicable
Default behavior: Not applicable
Exceptions: Not applicable
Exit codes: Not applicable
--help behavior: Unchanged.

### src/click/exceptions.py::MissingParameter.MissingParameter (raised for unmet requires)

Signature: Existing constructor unchanged; raised with param set to the Option whose companion is missing and param_type='parameter' for the missing companion's declaration
Types: param: Parameter | None; param_type: str
Default behavior: Unchanged from baseline.
Exceptions: Raised as MissingParameter; the message names both the supplying option and each missing companion.
Exit codes: Exit status 2 in standalone mode, unchanged from the existing UsageError path.
--help behavior: Not applicable.

## Requirements

- **REQ-1** Option accepts a new optional keyword 'requires'. When omitted or None, the option has no companion dependency and every parse outcome is identical to the baseline Option behavior. Argument and Parameter signatures are unchanged.
- **REQ-2** When an option with a non-empty requires tuple is supplied on the command line, every named companion must also be supplied on the command line or the parse fails. A companion counts as supplied only if its value source is the command line; defaults, environment variables, and default_map values do not satisfy the requirement.
- **REQ-3** If the option is not supplied on the command line, requires is not evaluated and no error is raised even if companions are absent.
- **REQ-4** When one or more companions are missing under REQ-2, the parser raises MissingParameter whose message lists every missing companion name in declaration order, and the error is raised before the command callback is invoked.
- **REQ-5** Option.__init__ raises TypeError when requires is not None and is a str, is not a sequence of strings, or contains an empty string. The check runs at construction and does not inspect the owning command.
- **REQ-6** Unknown companion names are not detected at construction. During parsing, an element of requires that matches no parameter name on the owning command raises RuntimeError, and this is not converted to a usage error.
- **REQ-7** Dependencies are not transitive: if option A requires B and B requires C, supplying A alone fails only because B is missing; C is evaluated only when B is supplied on the command line.
- **REQ-8** Exit codes and help output are unchanged. A successful parse exits 0 when the callback returns; the REQ-4 failure uses the existing usage-error exit status 2; --help text does not mention requires.
- **REQ-9** Behavior of the existing shared-parameter default resolution, as exercised by tests/test_defaults.py::test_shared_param_prefers_first_default, is unchanged; a requires declaration does not alter which default wins for shared parameter names.
- **REQ-10** Behavior of Choice argument metavar rendering, as exercised by tests/test_basic.py::test_choice_argument_optional_metavar, is unchanged; requires has no effect on metavars or help formatting.
