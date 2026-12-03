# Track results across a CLI invocation session

Let tests group multiple CliRunner invocations into a scoped session and inspect their results together, while preserving the existing behavior of each invocation.

## Locked Public API Contract

### click.testing.CliRunner.session

Signature: session(self) -> CliSession
Types: Returns a CliSession context manager bound to this runner.
Default behavior: No arguments or defaults.
Exceptions: Creating a session does not invoke a command. RuntimeError is raised if the returned session is entered more than once.
Exit codes: Not applicable; this method does not invoke a CLI command.
--help behavior: Unchanged; this method does not alter command help.

### click.testing.CliSession.__enter__

Signature: __enter__(self) -> CliSession
Types: Returns the active session.
Default behavior: No arguments or defaults.
Exceptions: Raises RuntimeError if the session has already been entered or has been exited.
Exit codes: Not applicable; entering a session does not invoke a CLI command.
--help behavior: Unchanged.

### click.testing.CliSession.invoke

Signature: invoke(self, cli: Command, args: str | cabc.Sequence[str] | None = None, input: str | bytes | t.IO[t.Any] | None = None, env: cabc.Mapping[str, str | None] | None = None, catch_exceptions: bool | None = None, color: bool = False, **extra: t.Any) -> Result
Types: Accepts the same command, argument, input, environment, exception-catching, color, and extra keyword argument types as CliRunner.invoke; returns its Result.
Default behavior: args=None, input=None, env=None, catch_exceptions=None, color=False; **extra is empty unless supplied. These defaults have the same meaning as for CliRunner.invoke.
Exceptions: Raises RuntimeError if called outside the active context. Otherwise preserves CliRunner.invoke exception behavior. A Result is added to the session only when invoke returns it; an exception propagated by invoke is not recorded.
Exit codes: The returned Result has the same exit_code as the corresponding CliRunner.invoke call. Session tracking does not change command exit codes.
--help behavior: Help output is captured in the Result exactly as for CliRunner.invoke; session tracking does not change help behavior.

### click.testing.CliSession.results

Signature: results: tuple[Result, ...]
Types: Read-only tuple of Results returned by successful session.invoke calls, in invocation order.
Default behavior: Empty tuple before any successful invocation.
Exceptions: Reading this property is permitted before, during, or after the session context and raises no session-state exception.
Exit codes: Not applicable; reading results does not invoke a CLI command.
--help behavior: Unchanged.

### click.testing.CliSession.last_result

Signature: last_result: Result | None
Types: The most recently recorded Result, or None if no invocation has returned a Result.
Default behavior: None before any successful invocation.
Exceptions: Reading this property is permitted before, during, or after the session context and raises no session-state exception.
Exit codes: Not applicable; reading this property does not invoke a CLI command.
--help behavior: Unchanged.

### click.testing.CliSession.__exit__

Signature: __exit__(self, exc_type: type[BaseException] | None, exc_value: BaseException | None, traceback: TracebackType | None) -> bool
Types: Implements the context-manager exit protocol and returns False.
Default behavior: Arguments are supplied by Python's context-manager protocol.
Exceptions: Does not suppress exceptions from the context body. After exit, further invoke calls raise RuntimeError; recorded results remain readable.
Exit codes: Not applicable; exiting a session does not invoke a CLI command.
--help behavior: Unchanged.

## Requirements

- **REQ-1** CliRunner.session() must provide a context manager whose active session is bound to the runner that created it. A session can be entered only once, and invoke is permitted only between successful entry and exit.
- **REQ-2** Each active-session invoke call must use the same command invocation semantics as the bound runner's CliRunner.invoke, including argument handling, input, environment overrides, color, extra keyword arguments, exception catching, output capture, and Result contents.
- **REQ-3** The session must record each Result returned by invoke in call order. Its results property returns an immutable tuple snapshot, and last_result returns the newest recorded Result or None when the session has recorded none. An invocation that raises rather than returning a Result must not add an entry.
- **REQ-4** Leaving the session context must not suppress an exception raised in the context body. The session's recorded results remain readable after exit, but invoking through that session after exit raises RuntimeError.
- **REQ-5** This behavior adds no CLI option or command. CLI exit codes, command help output, and the behavior of CliRunner.invoke outside a session are unchanged.
