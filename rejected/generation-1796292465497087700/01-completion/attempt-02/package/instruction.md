# Limit completion results through the completion API

Allow callers that use Click's shell-completion API directly to cap the number of returned completion items while preserving the existing result order and unlimited behavior by default.

## Locked Public API Contract

### click.shell_completion.ShellComplete.get_completions

Signature: get_completions(self, args: list[str], incomplete: str, *, limit: int | None = None) -> list[CompletionItem[str]]
Types: args is a list of strings; incomplete is a string; limit is a non-negative integer or None. bool is not accepted as an integer limit. The return value is a list of CompletionItem[str].
Default behavior: limit defaults to None, meaning no result limit. A limit of 0 returns an empty list.
Exceptions: Raises TypeError if limit is neither None nor an integer, or if it is a bool. Raises ValueError if limit is a negative integer. Other exceptions retain their existing behavior.
Exit codes: Unchanged. This API addition does not change the shell-completion protocol's exit codes: 0 for a supported instruction and 1 for a missing or unsupported instruction.
--help behavior: Unchanged. No CLI option is added, and command --help output and behavior are unchanged.

## Requirements

- **REQ-1** ShellComplete.get_completions accepts the optional keyword-only limit argument. When limit is None, it returns the same completion items, in the same order, as an invocation without the argument.
- **REQ-2** When limit is a non-negative integer, get_completions returns at most that many items from the beginning of the completion list, preserving their original order. A limit of 0 returns an empty list.
- **REQ-3** A negative integer limit raises ValueError. A bool or a value that is neither an integer nor None raises TypeError.
- **REQ-4** The shell-completion CLI does not expose or apply a result limit: its existing invocation of get_completions continues to use the default limit of None. CLI exit codes and --help behavior are unchanged.
