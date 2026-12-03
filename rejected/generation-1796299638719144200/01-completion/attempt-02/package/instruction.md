# Limit shell completion results

Allow a shell completion class to cap the number of candidates returned, while preserving candidate order and leaving unlimited completion as the default.

## Locked Public API Contract

### click.shell_completion.ShellComplete.max_completions

Signature: class attribute: max_completions: int | None
Types: A positive integer limits the number of returned CompletionItem objects. None disables the limit. bool, zero, negative integers, and non-integers are invalid.
Default behavior: None.
Exceptions: ShellComplete.get_completions raises ValueError if max_completions is not None and is not a positive integer. Exceptions raised by completion callbacks or parameter types are otherwise unchanged.
Exit codes: For a valid setting, completion command exit codes are unchanged: 0 for a recognized completion instruction and 1 for an unrecognized shell or instruction. An invalid setting produces no completion output and exits with status 1.
--help behavior: --help behavior is unchanged; the setting does not alter generated help.

## Requirements

- **REQ-1** A ShellComplete subclass may set max_completions to a positive integer to limit the candidates returned by get_completions. The default is None, which retains the existing unlimited behavior.
- **REQ-2** When a limit is set, get_completions returns at most that many candidates, taking them in the order they would otherwise be returned. The limit applies uniformly to candidates from command and parameter completion.
- **REQ-3** Limiting candidates does not alter the contents or ordering of retained CompletionItem objects. With max_completions set to None, completion results are unchanged.
- **REQ-4** A configured value other than None or a positive integer, including bool, raises ValueError from get_completions. During CLI completion, this configuration error produces no completion output and exit status 1.
- **REQ-5** The signatures of existing completion functions and methods are unchanged. Completion callback and parameter-type exceptions retain their existing behavior.
- **REQ-6** Generated command help and --help behavior are unchanged.
