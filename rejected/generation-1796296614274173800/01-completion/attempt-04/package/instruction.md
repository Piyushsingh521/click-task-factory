# Fall back to type completions when a custom provider defers

Allow a parameter's custom completion callback to defer to its parameter type when it has no context-specific candidates, while preserving the distinction between deferring and intentionally returning no completions.

## Locked Public API Contract

### click.core.Parameter.shell_complete

Signature: (self, ctx: Context, incomplete: str) -> list[CompletionItem]
Types: The configured custom completion callback may return list[CompletionItem] or None. The public method continues to return list[CompletionItem]. When the callback returns None, the method obtains the result from self.type.shell_complete(ctx, self, incomplete).
Default behavior: Unchanged. If no custom callback is configured, completion continues to use the parameter type.
Exceptions: Exceptions raised by the custom callback or the parameter type's shell_complete method propagate unchanged. No exception is raised solely because the custom callback returns None.
Exit codes: Unchanged. Completion command exit codes and completion protocol status are not altered by fallback.
--help behavior: Unchanged. Command and parameter help output is not altered.

## Requirements

- **REQ-1** When a parameter has a custom completion callback and that callback returns None, Parameter.shell_complete(ctx, incomplete) must call the parameter type's shell_complete method with the same ctx, the parameter itself, and the same incomplete string, then return that method's result.
- **REQ-2** A custom callback result of an empty list means that the callback intentionally supplies no candidates: return the empty list without calling the parameter type's shell_complete method. A non-empty list is returned unchanged and also does not invoke the type completion method.
- **REQ-3** If no custom completion callback is configured, behavior is unchanged: Parameter.shell_complete(ctx, incomplete) obtains candidates from the parameter type's shell_complete(ctx, parameter, incomplete).
- **REQ-4** The completion callback and parameter type are each invoked at most once for a single Parameter.shell_complete call. Exceptions from whichever is invoked propagate unchanged; fallback does not catch or transform them.
- **REQ-5** CLI completion output, candidate formatting, completion exit codes, and --help behavior are unchanged except that candidates returned by the parameter type are used when a custom callback returns None.
