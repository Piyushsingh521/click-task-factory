# Technical Explanation — Coding Task Factory

## 1. Architecture & Design Decisions

The factory separates **candidate generation**, **anti-leakage packaging**, and **execution-backed acceptance** into strict stages:

1. **Pinned Baseline & AST Indexing (`factory/repo_indexer.py`)**
   - Verifies a clean `pallets/click` checkout at `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, `BSD-3-Clause`) using `-c safe.directory=*` and `-c core.autocrlf=false`.
   - Parses `src/click/*.py` and `tests/*.py` via Python `ast` and indexes symbols across **5 orthogonal behavioral axes**.
   - Explicitly records existing Click behaviors (such as `envvar=[...]` first-match fallback in `Parameter.resolve_envvar_value`) so the spec generator avoids duplicating upstream functionality.

2. **Locked Behavioral Spec (`factory/spec_generator.py`)**
   - Generates `spec.json` with a **Locked Public API Contract** (exact parameter/class/method names, types, default behavior, error classes, exit codes) and numbered requirements `REQ-1 .. REQ-N`.
   - Renders `instruction.md` deterministically from `spec.json` — this is the only task description visible to an evaluated agent.

3. **3-Role Blind Isolation (`test_generator.py` vs `patch_generator.py`)**
   - **Test Author (`factory/test_generator.py`):** Sees only the repo index, `spec.json`, and `instruction.md` — **never** `reference.patch`. Generates `tests/test_feature.py` using public Click APIs (`CliRunner`, `inspect.signature`), `tests/fail_to_pass.json` (mapped to `REQ-x`), and `tests/pass_to_pass.json` (real upstream Click tests + legacy assertions). Enforces zero network, zero credentials, and zero private `_` attribute usage.
   - **Oracle Implementer (`factory/patch_generator.py`):** Sees only the repo index, focused AST sources (`_focus_sources`), `spec.json`, and `instruction.md` — **never** `test_feature.py`. Applies edits in a detached `git worktree` with `core.autocrlf=false` and exports `solution/reference.patch`.

4. **Targeted Mutation Gate (`factory/mutator.py`)**
   - Generates 2–4 distinct, plausible broken implementations per task (each tied to a specific `REQ-x` while preserving legacy behavior) to prove the test suite catches real bugs rather than trivial happy paths.

5. **Harbor `0.25.0` Packager & Verifier (`packager.py`, `verifier.py`, `harbor_runner.py`)**
   - Emits `schema_version = "1.4"` packages with `verifier.environment_mode = "separate"`, LF line endings on all scripts/Dockerfiles, `less` + `git` installed, and `upstream.tar` built via `git archive` (no `.git` history or solution/test leakage).
   - `verifier.py` runs `pytest` inside the separate verifier container, normalizes parameterized upstream nodeids, treats `pytest.raises` failures as behavioral `assertion_failed`, and writes `/logs/verifier/reward.txt`, `/logs/verifier/reward.json`, and `/logs/verifier/cases.json`.
   - Acceptance requires: `harbor lint` (`[]`), `nop` == `0.0` (all `pass_to_pass` pass, all `fail_to_pass` fail behaviorally), `oracle` == `1.0` (all feature & regression tests pass), and **every** mutant `< 1.0` with `pass_to_pass` intact.

## 2. Task Variation Strategy

Tasks are partitioned across 5 distinct Click subsystems and behavioral contracts so no two tasks test the same mechanism:
1. `parameter-dependencies` (`conditional-option-requirements`): Cross-option runtime dependency validation and source activation rules.
2. `input-sources` (`merge-multiple-envvars`): Aggregating values across multiple environment variables vs. Click's existing first-match `envvar=[...]` fallback.
3. `help-output` (`custom-help-sections`): Rendering grouped option sections in `--help` formatting with deterministic ordering.
4. `completion` (`completion-result-limit`): Bounding and preserving order of shell completion candidates.
5. `testing-sessions` (`invocation-sessions`): Stateful multi-step `CliRunner` invocation session tracking with isolated filesystem persistence.

## 3. Core Assumptions & Reused Components

- **Target Repository:** `pallets/click` (`8.5.1`, `BSD-3-Clause`). Offline baseline Docker `pytest` verified (`2434 passed, 24 skipped, 31000 deselected, 1 xfailed` in `17.39s`).
- **Reused Frameworks & Tools:** Harbor `0.25.0`, Docker Desktop `29.9.3` (Linux containers), `pytest 8.4.2`, `litellm 1.111.1`, `pydantic`, `python-dotenv`, Click's `CliRunner`.
- **Execution Policy:** All generated task containers run with `network_mode = "no-network"` and zero API keys (`GROQ_API_KEY` / `OPENAI_API_KEY` stripped from Harbor subprocess env).

## 4. Mandatory Model & Tool Disclosure

Per Participant Guide (Page 4), all models, coding agents, and tools used in building and running this project are disclosed below:
- **Coding Agents Used During Development:** OpenAI Codex and Google Antigravity (Gemini-powered agentic IDE assistant).
- **LLM Endpoints Tested / Used by the Factory Pipeline (`evidence/model-usage.jsonl`):**
  - `openai/deepseek-v4-1-flash-1017` via `https://coarena.ai/api/v1` (generated accepted Task 1: `conditional-option-requirements`)
  - `openai/gpt-6-luna` via `https://coarena.ai/api/v1` (generated accepted Tasks 2–5: `custom-help-sections`, `invocation-sessions`, `merge-multiple-envvars`, `completion-result-limit`)
  - Earlier pipeline/rate-limit trials also logged calls against `groq/openai/gpt-oss-120b`, `groq/qwen/qwen3.8-27b`, `gemini/gemini-3.8-flash`, `openrouter/google/gemma-4-31b-it:free`, `openai/claude-haiku-5.5` (`freemodel.in`), and local `ollama/qwen2.5-coder:7b` / `ollama/qwen2.5-coder:3b`.
- **CLI & Runtime Tools:** Python `3.13.9`, Git `2.55.0.windows.3`, Docker `29.9.3`, Harbor `0.25.0`, LiteLLM `1.111.1`, Pytest `8.4.2`.
