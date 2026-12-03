# Task Variation Report (5 Distinct Click Axes)

All 5 accepted tasks target `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`8.5.1`, `BSD-3-Clause`) and exercise orthogonal subsystems, contracts, and failure modes:

| # | Slug | Behavioral Axis | Title | REQs | Primary Contract & Reasoning Tested |
| :--- | :--- | :--- | :--- | :---: | :--- |
| 1 | `conditional-option-requirements` | `parameter-dependencies` | Conditional option requirements | 6 | Cross-option runtime dependency validation (`requires`), CLI/envvar/prompt source activation vs. defaults, parameter-order reporting, `MissingParameter` exit code 2. |
| 2 | `merge-multiple-envvars` | `input-sources` | Merge environment variables for multiple options | 8 | Opt-in multi-envvar aggregation vs. Click's existing first-match `envvar=[...]` fallback, CLI precedence, empty/unset envvar handling. |
| 3 | `custom-help-sections` | `help-output` | Custom sections in command help | 7 | Grouping options into named `--help` sections with deterministic ordering, hidden options, and unchanged default layout when unused. |
| 4 | `completion-result-limit` | `completion` | Limit shell completion results | 6 | Bounding shell completion candidate lists while preserving ranking/order, edge cases (`0`, `None`, negative), and legacy completion behavior. |
| 5 | `invocation-sessions` | `testing-sessions` | Track results across a CLI invocation session | 5 | Stateful multi-step `CliRunner` invocation session helper with shared isolated filesystem persistence, per-step results, and error-stopping policy. |
