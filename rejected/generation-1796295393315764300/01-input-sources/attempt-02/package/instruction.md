# Merge environment variables for multiple options

Add an opt-in way for a multiple-valued option to collect values from every non-empty environment variable in its envvar list, while preserving the existing first-non-empty behavior by default.

## Locked Public API Contract

### click.Option.__init__

Signature: Add the keyword-only parameter `envvar_merge: bool = False`; all existing parameters, their order, and their defaults remain unchanged.
Types: `envvar_merge` is a bool. It controls whether a multiple-valued option aggregates values from all configured environment variables.
Default behavior: `envvar_merge` defaults to `False`. When false, environment-variable resolution is unchanged.
Exceptions: Construction with `envvar_merge=True` and `multiple=False` raises `ValueError` with the message `envvar_merge requires multiple=True`. No other new exception behavior is introduced.
Exit codes: Unchanged: successful CLI invocations exit with code 0, and invalid values reported through Click's normal parameter-conversion error handling exit with code 2.
--help behavior: Unchanged: `envvar_merge` is configuration for the option, not a command-line option, and does not appear in generated command help.

## Requirements

- **REQ-1** Add the `envvar_merge` keyword-only constructor parameter to `click.Option` with the signature and default stated in the API. Existing option construction and behavior remain unchanged when the parameter is omitted or false.
- **REQ-2** `envvar_merge=True` is valid only when `multiple=True`; otherwise option construction raises `ValueError("envvar_merge requires multiple=True")`.
- **REQ-3** When `envvar_merge=True` and the option has multiple environment-variable names, inspect those names in their configured order. Skip each variable that is unset or has an empty-string value, and include the value from every remaining variable.
- **REQ-4** Split each included environment-variable value using the option type's existing `split_envvar_value` behavior, then concatenate the resulting tokens in environment-variable order. Do not deduplicate tokens; repeated values are retained.
- **REQ-5** Convert the concatenated tokens using the option's existing type and multiple-value conversion rules. The resulting value has the normal multiple-option value shape, and its parameter source is `ParameterSource.ENVIRONMENT`.
- **REQ-6** If every configured environment variable is unset or empty, treat the environment source as absent and continue through Click's existing value-source precedence and fallback behavior. A non-empty environment value that splits to no tokens is still an environment-sourced value, converted according to the existing multiple-option rules.
- **REQ-7** When `envvar_merge=False`, including when it is omitted, a list of environment-variable names retains the existing behavior: use the first non-empty value only, without aggregation.
- **REQ-8** Command-line exit codes and generated help behavior are unchanged. Aggregated values that fail normal type conversion use Click's existing parameter error handling and exit code; this feature introduces no separate CLI error or help entry.
