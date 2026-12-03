# Limit serialized shell completions

Allow applications with large completion candidate sets to cap the number of candidates serialized for a shell, while preserving the existing candidate order and leaving the uncapped default unchanged.

## Locked Public API Contract

### click.shell_completion.ShellComplete.max_completions

Signature: class attribute: max_completions: int | None = None
Types: None or a positive int; bool is not accepted as an int for this setting.
Default behavior: None, which means there is no limit.
Exceptions: When set to a value other than None or a positive int, ShellComplete.complete() raises ValueError.
Exit codes: The setting does not change shell_complete()'s return values: 0 for a recognized completion instruction and 1 for an unrecognized instruction. A ValueError from invalid configuration propagates; if uncaught by the application, the CLI process exits with status 1.
--help behavior: Unchanged; this class attribute adds no CLI option or help entry.

### click.shell_completion.ShellComplete.complete

Signature: complete(self) -> str
Types: Returns a str containing formatted completion items separated by newline characters.
Default behavior: The method signature and behavior are unchanged when max_completions is None.
Exceptions: Raises ValueError if max_completions is not None and is not a positive int; other exceptions from existing completion or formatting behavior are unchanged.
Exit codes: Unchanged: the method returns completion text and does not itself define a CLI exit code. shell_complete() retains its existing 0 and 1 return values for recognized and unrecognized instructions, respectively.
--help behavior: Unchanged.

## Requirements

- **REQ-1** ShellComplete exposes the max_completions class attribute with a default of None. None means completion output is unlimited. A positive integer sets the maximum number of serialized completion items. bool, zero, negative integers, and values of other types are invalid and cause complete() to raise ValueError.
- **REQ-2** When max_completions is a positive integer, ShellComplete.complete() formats and serializes at most that many items, taking the first items in the order returned by get_completions(). It does not reorder or deduplicate the retained items. If fewer items are available, all are serialized; if none are available, the result is an empty string.
- **REQ-3** The cap applies to ShellComplete.complete() output only. ShellComplete.get_completions(args, incomplete) continues to return the full completion list, and its signature, return type, and exception behavior are unchanged. With max_completions set to None, complete() retains its existing formatting and newline-joining behavior.
- **REQ-4** The cap does not change completion instruction recognition, shell formatting, or CLI exit codes: shell_complete() continues to return 0 for a recognized instruction and 1 for an unrecognized instruction. Invalid max_completions configuration raises ValueError during completion; if uncaught by the application, the CLI process exits with status 1.
- **REQ-5** CLI help output is unchanged. max_completions is configured on a ShellComplete subclass or instance and is not exposed as a command-line option.
