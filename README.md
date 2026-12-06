# Innodata AI Hackathon — Coding Task Factory (`pallets/click`)

An automated coding task factory that inspects a pinned, clean checkout of [`pallets/click`](https://github.com/pallets/click) (`8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, `BSD-3-Clause`) and generates, packages, and validates substantively different feature-development tasks conforming to **Harbor `0.25.0`** (`schema_version = "1.4"`).

Each generated task is isolated in an offline Docker container (`network_mode = "no-network"`), verified with **3-role blind isolation** (test author never sees the reference patch; oracle implementer never sees the generated tests), and gated against **targeted mutants** to prove the test suite catches real implementation bugs.

---

## Table of Contents

- [Prerequisites](#prerequisites)
- [Step-by-Step Setup & Running Commands](#step-by-step-setup--running-commands)
- [Pipeline Architecture](#pipeline-architecture)
- [Directory Structure](#directory-structure)
- [Accepted Tasks & Behavioral Axes](#accepted-tasks--behavioral-axes)
- [CLI Reference](#cli-reference)
- [Troubleshooting & Platform Notes](#troubleshooting--platform-notes)
- [Additional Documentation](#additional-documentation)

---

## Prerequisites

- **OS:** Windows (with Docker Desktop in **Linux containers** mode) or Linux
- **Python:** `3.13.x` (`requires-python >= 3.12`, verified on `3.13.9`)
- **Harbor CLI:** `harbor==0.25.0`
- **Docker:** Running Linux container engine (`29.9.3` verified)
- **Git:** `2.x+`
- **Model API Access** (required only for `generate`; not needed for `replay`, `validate`, or `tests_factory/`):
  Configure in `.env` or environment variables (never committed or baked into task containers):
  - `FACTORY_MODEL` — LiteLLM model identifier (e.g., `openai/gpt-6-luna`, `gemini/gemini-3.8-flash`, `groq/openai/gpt-oss-120b`, `ollama/qwen2.5-coder:7b`)
  - Provider API key matching the model prefix:
    - `OPENAI_API_KEY` (and optional `FACTORY_API_BASE` or `OPENAI_API_BASE` for OpenAI-compatible endpoints)
    - `GEMINI_API_KEY`
    - `GROQ_API_KEY`
    - `OPENROUTER_API_KEY`
    - `MISTRAL_API_KEY`
    - `ANTHROPIC_API_KEY`
    - `GITHUB_API_KEY`
    - `ollama/...` requires no API key

---

## Step-by-Step Setup & Running Commands

### Step 1: Create Virtual Environment & Install Dependencies

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e . pytest==8.4.2
```

**Linux / macOS (Bash):**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e . pytest==8.4.2
```

### Step 2: Clone and Pin `pallets/click`

Clone Click into `vendor/click` and check out the exact pinned commit (`8.5.1`):

```powershell
git clone https://github.com/pallets/click.git vendor/click
git -C vendor/click checkout --detach cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
git -C vendor/click rev-parse HEAD
git -C vendor/click status --porcelain
```

Expected output:
- `rev-parse HEAD` prints `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- `status --porcelain` prints nothing (clean working tree)

### Step 3: Verify Tools & Run Factory Unit Tests

Confirm Docker, Harbor, and the factory's own unit tests are healthy:

```powershell
docker info
harbor --version
python -m pytest tests_factory/
```

Expected: `harbor` reports `0.25.0` and `tests_factory/` reports `57 passed`.

*(Optional)* To rebuild and verify the offline Click baseline Docker image (`Dockerfile.baseline`) from scratch, follow [docs/phase-0.md](docs/phase-0.md). Note that `evidence/baseline.json` already records the verified Phase 0 baseline proof required by `factory generate`.

### Step 4: Configure Model Credentials (For Task Generation)

Create a `.env` file in the repository root (already listed in `.gitignore`):

```dotenv
FACTORY_MODEL=openai/gpt-6-luna
OPENAI_API_KEY=your_api_key_here
# Optional custom OpenAI-compatible base URL:
# FACTORY_API_BASE=https://your-endpoint/v1
```

### Step 5: Generate New Tasks

> **Tip:** Run generation in a separate fresh clone if you want to keep `tasks/` and `evidence/` outputs independent of an existing submission checkout.

Generate tasks across all 5 behavioral axes:
```powershell
python -m factory generate --seed 59 --max-retries 4
```

Generate a task for a specific behavioral axis:
```powershell
python -m factory generate --axis parameter-dependencies --seed 53 --max-retries 4
```

Generate a fixed number of accepted tasks:
```powershell
python -m factory generate --count 2 --seed 42 --temperature 0.0 --max-retries 3
```

### Step 6: Replay & Validate Accepted Tasks

Replay all 5 accepted tasks in `tasks/` inside fresh Docker containers and compare rewards against saved gate evidence:

```powershell
python -m factory replay --tasks-dir tasks
```

Validate a single task package (runs `harbor lint`, `nop`, and `oracle` gates):

```powershell
python -m factory validate tasks/conditional-option-requirements
```

Or run Harbor CLI commands directly on any task package:

```powershell
harbor lint tasks/conditional-option-requirements
harbor run -p tasks/conditional-option-requirements -a nop -k 1 -o evidence/manual_nop --no-delete -y
harbor run -p tasks/conditional-option-requirements -a oracle -k 1 -o evidence/manual_oracle --no-delete -y
```

---

## Pipeline Architecture

The factory separates **candidate generation**, **anti-leakage packaging**, and **execution-backed acceptance** into strict sequential stages with stage-level retry caching (`factory/__main__.py`):

```text
[1. Repo Indexer] ──> [2. Spec Generator]
 (AST + Baseline)      (spec.json + instruction.md)
                              │
               ┌──────────────┴──────────────┐
               ▼                             ▼
      [3. Test Author]             [4. Oracle Implementer]
     (Blind to patch)                 (Blind to tests)
               │                             │
               │                             ├──> [5. Mutator]
               │                             │    (2-4 broken patches)
               ▼                             ▼         │
              [6. Harbor Packager] <─────────┘         │
              (schema 1.4 + upstream.tar)              │
                              │                        │
                              ▼                        ▼
                    [7. Harbor Gates] <────────────────┘
                    (lint + nop + oracle + mutants)
                              │
            ┌─────────────────┼─────────────────┐
            ▼                 ▼                 ▼
        [Accepted]      [Fail + Retry]     [Exhausted]
      tasks/{slug}/    (cached stages)    rejected/{run}/
```

### Stage-by-Stage Breakdown

1. **Pinned Baseline & AST Indexing (`factory/repo_indexer.py`)**
   - Verifies `evidence/baseline.json` (`status == "passed"`) and checks `vendor/click` is a clean checkout at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` with `BSD-3-Clause` license.
   - Parses `src/click/*.py` and `tests/*.py` via Python `ast` and partitions symbols across **5 orthogonal behavioral axes**.
   - Records existing upstream Click behaviors (e.g., `envvar=[...]` first-match fallback) so generated specs do not duplicate existing features.

2. **Locked Behavioral Specification (`factory/spec_generator.py`)**
   - Produces `spec.json` defining a **Locked Public API Contract** (exact parameter/class/method names, types, defaults, error classes, and exit codes) and consecutive requirements `REQ-1 .. REQ-N`.
   - Deterministically renders `instruction.md` from `spec.json`. This is the **only** task description shown to an evaluated agent.

3. **3-Role Blind Isolation (`factory/test_generator.py` & `factory/patch_generator.py`)**
   - **Test Author (`test_generator.py`):** Sees only the repo index, `spec.json`, and `instruction.md` — **never** `reference.patch`. Generates `tests/test_feature.py` using public Click APIs (`CliRunner`, `inspect.signature`), `tests/fail_to_pass.json` (mapped to `REQ-x`), and `tests/pass_to_pass.json` (real upstream Click tests + legacy assertions). Enforces zero network access, zero credentials, and zero private `_` attribute access.
   - **Oracle Implementer (`patch_generator.py`):** Sees only the repo index, focused AST sources (`_focus_sources`), `spec.json`, and `instruction.md` — **never** `test_feature.py`. Applies edits in a detached `git worktree` and exports `solution/reference.patch`.

4. **Targeted Mutation Gate (`factory/mutator.py`)**
   - Generates 2–4 distinct, plausible broken implementations per candidate, each violating a specific `REQ-x` while preserving legacy behavior.
   - Proves the test suite catches real bugs rather than trivial happy paths.

5. **Harbor `0.25.0` Packager (`factory/packager.py`)**
   - Builds task packages conforming to `evidence/harbor-task-schema.json` (`schema_version = "1.4"`, `verifier.environment_mode = "separate"`).
   - Enforces LF line endings on all scripts and Dockerfiles, installs `less` and `git`, and packages `upstream.tar` via `git archive` (no `.git` history, solution, or test leakage).

6. **Execution-Backed Acceptance Gates (`factory/harbor_runner.py` & `factory/verifier.py`)**
   - Strips API keys from the Harbor subprocess environment and runs containers with `network_mode = "no-network"`.
   - `verifier.py` runs `pytest` inside the separate verifier container, normalizes parameterized upstream nodeids, classifies `pytest.raises` failures as behavioral `assertion_failed`, and writes `/logs/verifier/reward.txt`, `/logs/verifier/reward.json`, and `/logs/verifier/cases.json`.
   - **Acceptance criteria:**
     - `harbor lint` returns `[]` (no findings)
     - `nop` reward == `0.0` (all `pass_to_pass` pass; all `fail_to_pass` fail behaviorally)
     - `oracle` reward == `1.0` (all `fail_to_pass` and `pass_to_pass` tests pass)
     - **Every** mutant scores `< 1.0` on `fail_to_pass` while keeping `pass_to_pass` intact
   - On failure, `generate_one` caches valid upstream stages, feeds structured diagnostics back to the failing stage, and archives failed attempts under `rejected/`.

---

## Directory Structure

```text
.
├── .env                          # Local LLM API keys / model config (gitignored)
├── .gitattributes                # Git line-ending rules
├── .gitignore                    # Ignores vendor/, evidence/runs/, .env, etc.
├── Dockerfile.baseline           # Offline Click 8.5.1 baseline verification image
├── pyproject.toml                # Package metadata & dependencies (harbor, litellm, pydantic)
├── README.md                     # Project guide (this file)
│
├── factory/                      # Core task factory package
│   ├── __init__.py
│   ├── __main__.py               # CLI entrypoint (generate, validate, replay) & retry loop
│   ├── repo_indexer.py           # Baseline verification & AST symbol indexing across 5 axes
│   ├── spec_generator.py         # Generates spec.json and deterministic instruction.md
│   ├── test_generator.py         # Blind test author (test_feature.py, fail_to_pass, pass_to_pass)
│   ├── patch_generator.py        # Blind oracle implementer via detached git worktree
│   ├── mutator.py                # Generates 2-4 targeted mutant patches per candidate
│   ├── packager.py               # Emits Harbor 0.25.0 (schema 1.4) packages + upstream.tar
│   ├── verifier.py               # In-container pytest runner & reward/cases JSON writer
│   ├── harbor_runner.py          # Runs harbor lint & harbor run (nop, oracle, mutants)
│   ├── evidence.py               # Records baseline, acceptance, traceability & replay matrices
│   └── llm_client.py             # LiteLLM wrapper with schema enforcement & rate-limit handling
│
├── tests_factory/                # Unit tests for the factory itself (57 tests)
│   ├── conftest.py
│   ├── fixtures.py
│   ├── dry_run.py
│   ├── test_harbor_runner.py
│   ├── test_llm_client.py
│   ├── test_packager.py
│   └── test_phase2.py
│
├── tasks/                        # 5 accepted, Harbor-validated task packages
│   ├── completion-result-limit/
│   ├── conditional-option-requirements/
│   ├── custom-help-sections/
│   ├── invocation-sessions/
│   └── merge-multiple-envvars/
│
├── rejected/                     # Rejection records (rejection.json) & staged packages from failed runs
├── evidence/                     # Verification proofs & reports
│   ├── baseline.json             # Phase 0 Docker + Harbor + Click 8.5.1 baseline proof
│   ├── harbor-task-schema.json   # Harbor 0.25.0 TaskConfig JSON schema (v1.4)
│   ├── summary_matrix.md         # Gate rewards & timings for all 5 accepted tasks
│   ├── variation_report.md       # Comparison across the 5 behavioral axes
│   ├── model-usage.jsonl         # Logged LLM calls, tokens, and model identifiers
│   ├── traceability/             # Requirement-to-test traceability artifacts
│   └── runs/                     # Timestamped generation, validation & replay logs (gitignored)
│
├── docs/                         # Supplemental documentation
│   ├── technical_explanation.md  # Architecture, assumptions & mandatory model/tool disclosure
│   ├── phase-0.md                # Phase 0 baseline verification commands
│   ├── manual_fixes.md           # Ledger of infrastructure & pipeline fixes
│   ├── demo_script.md            # Walkthrough demo script
│   └── ppt_slide_content.txt     # Presentation slide notes
│
└── vendor/
    └── click/                    # Pinned pallets/click 8.5.1 checkout (gitignored)
```

### Structure of Each Task Package (`tasks/<slug>/`)

```text
tasks/<slug>/
├── instruction.md                # Task prompt visible to evaluated agents
├── spec.json                     # Locked API contract & REQ-1..REQ-N definitions
├── task.toml                     # Harbor 0.25.0 config (schema 1.4, separate verifier)
├── environment/
│   ├── Dockerfile                # Builds offline Click environment from upstream.tar
│   └── upstream.tar              # Clean git archive of Click 8.5.1 (no .git history)
├── solution/
│   ├── reference.patch           # Oracle patch (hidden from environment & test author)
│   └── solve.sh                  # Applies reference.patch in container
└── tests/
    ├── Dockerfile                # Separate verifier image
    ├── test.sh                   # Verifier entrypoint (LF line endings)
    ├── verify.py                 # Pytest runner & reward/cases reporter
    ├── test_feature.py           # Public-API feature & legacy tests
    ├── fail_to_pass.json         # Feature test IDs mapped to REQ-x
    ├── pass_to_pass.json         # Upstream & legacy regression test IDs
    └── upstream.tar              # Clean source archive for verifier isolation
```

---

## Accepted Tasks & Behavioral Axes

All 5 accepted tasks target distinct Click subsystems and behavioral contracts ([evidence/variation_report.md](evidence/variation_report.md), [evidence/summary_matrix.md](evidence/summary_matrix.md)):

| Task Slug | Behavioral Axis | REQs | Nop | Oracle | Mutants (Rewards) | Summary |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `conditional-option-requirements` | `parameter-dependencies` | 6 | `0` (F 0/15, R 2/2) | `1` (F 15/15, R 2/2) | `0.933`, `0.933`, `0.867`, `0.533` | Cross-option `requires` dependency validation, source activation vs. defaults, `MissingParameter` exit code 2 |
| `merge-multiple-envvars` | `input-sources` | 8 | `0` (F 0/6, R 3/3) | `1` (F 6/6, R 3/3) | `0.833`, `0.667`, `0.833` | Opt-in multi-envvar aggregation vs. Click's first-match `envvar=[...]` fallback |
| `custom-help-sections` | `help-output` | 7 | `0` (F 0/10, R 3/3) | `1` (F 10/10, R 3/3) | `0.9`, `0.9`, `0.9`, `0.9` | Grouping options into named `--help` sections with deterministic ordering |
| `completion-result-limit` | `completion` | 6 | `0` (F 0/7, R 2/2) | `1` (F 7/7, R 2/2) | `0.714`, `0.857`, `0.857` | Bounding shell completion candidate lists while preserving order and edge cases (`0`, `None`, negative) |
| `invocation-sessions` | `testing-sessions` | 5 | `0` (F 0/5, R 4/4) | `1` (F 5/5, R 4/4) | `0.8`, `0.8`, `0.4`, `0.8` | Stateful multi-step `CliRunner` invocation session helper with isolated filesystem persistence |

*(F = feature tests passed, R = regression `pass_to_pass` tests passed)*

---

## CLI Reference

The factory CLI (`python -m factory`) supports three subcommands:

- **`generate`** *(default if flags are passed without a subcommand)*
  - `--axis <axis>` — Target axis (`parameter-dependencies`, `input-sources`, `help-output`, `completion`, `testing-sessions`). Repeatable; defaults to all 5 axes.
  - `--count <int>` — Number of accepted tasks to produce (defaults to number of selected axes).
  - `--seed <int>` — Random seed for LLM calls (default: `42`).
  - `--temperature <float>` — Sampling temperature (default: `0.0`).
  - `--max-retries <int>` — Retries after the first attempt per task slot (default: `3`).
  - `--root <path>` — Workspace root (default: current working directory).

- **`validate <task_dir>`**
  - Runs `harbor lint`, `nop`, and `oracle` gates on a task directory.
  - `--cleanup / --no-cleanup` — Whether to remove Harbor run containers/artifacts after validation (default: `--no-cleanup`).
  - `--root <path>` — Workspace root.

- **`replay`**
  - Re-runs all published tasks under `--tasks-dir` (default: `tasks`) in fresh Docker containers and compares against saved `gates.json`.
  - `--tasks-dir <path>` — Directory containing task packages (default: `tasks`).
  - `--cleanup / --no-cleanup` — Clean up run containers after replay (default: `--cleanup`).
  - `--root <path>` — Workspace root.

---

## Troubleshooting & Platform Notes

- **Windows paths with spaces:** `factory/harbor_runner.py` automatically stages task directories into a space-free temporary directory before invoking Harbor, and prepends Docker Desktop's `resources\bin` to `PATH`.
- **Line endings (CRLF vs. LF):** `packager.py` enforces LF line endings on `Dockerfile`, `solve.sh`, and `test.sh`, and `solve.sh` passes `--ignore-whitespace` to `git apply` so Windows-generated patches apply cleanly inside Linux containers.
- **Docker Engine not running:** Ensure Docker Desktop is running and switched to **Linux containers** before running `generate`, `validate`, `replay`, or `harbor run`.
- **Rate limits / API errors:** `LLMClient` automatically retries transient rate limits (`MAX_RETRY_WAIT = 65s`) and logs every call to `evidence/model-usage.jsonl`.

---

## Additional Documentation

- [docs/technical_explanation.md](docs/technical_explanation.md) — Architecture, design decisions, task variation strategy, and mandatory model/tool disclosure
- [docs/phase-0.md](docs/phase-0.md) — Phase 0 Harbor & Click baseline verification guide
- [docs/manual_fixes.md](docs/manual_fixes.md) — Ledger of infrastructure and pipeline adjustments
- [docs/demo_script.md](docs/demo_script.md) — Walkthrough demo script
