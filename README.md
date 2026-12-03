# Innodata AI Hackathon — Coding Task Factory (`pallets/click`)

An automated coding task factory that inspects a pinned, clean checkout of `pallets/click` (`8.5.1`, `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, `BSD-3-Clause`) and generates, packages, and validates substantively different feature-development tasks conforming to **Harbor `0.25.0`** (`schema_version = "1.4"`).

## Prerequisites

- **OS:** Windows (with Docker Desktop Linux containers) or Linux
- **Python:** `3.13.x`
- **Harbor CLI:** `pip install "harbor==0.25.*"` (`0.25.0` verified)
- **Docker:** Running Linux container engine (`29.9.3` verified)
- **Git:** `2.x+`
- **Model API Access:** Stored in `.env` or environment variables (never committed or baked into tasks):
  - `OPENAI_API_KEY` + optional `OPENAI_API_BASE` + `FACTORY_MODEL` (or `GEMINI_API_KEY` / `GROQ_API_KEY` / `ollama/...`)

## Quick Start

1. **Install factory dependencies / verify baseline:**
   ```powershell
   pip install "harbor==0.25.*"
   python -m pytest tests_factory/
   ```
   Expected: `57 passed`.

2. **Generate tasks across distinct behavioral axes:**
   ```powershell
   python -m factory generate --seed 59 --max-retries 4
   ```
   Or target a single axis:
   ```powershell
   python -m factory generate --axis parameter-dependencies --seed 53 --max-retries 4
   ```

3. **Replay all 5 accepted tasks in fresh Docker containers:**
   ```powershell
   python -m factory replay --tasks-dir tasks
   ```

4. **Validate a single task package directly with Harbor:**
   ```powershell
   harbor lint tasks/conditional-option-requirements
   harbor run -p tasks/conditional-option-requirements -a nop -k 1 -o evidence/manual_nop --no-delete -y
   harbor run -p tasks/conditional-option-requirements -a oracle -k 1 -o evidence/manual_oracle --no-delete -y
   ```

## Repository Layout

- `factory/` — Automated pipeline (`repo_indexer.py`, `spec_generator.py`, `test_generator.py`, `patch_generator.py`, `mutator.py`, `packager.py`, `harbor_runner.py`, `evidence.py`, `verifier.py`, `llm_client.py`, `__main__.py`)
- `tests_factory/` — Unit tests for packager, LF enforcement, Harbor gate parsing, LLM client, and retry logic (`57 passed`)
- `tasks/` — 5 accepted, Harbor-validated Click feature task packages
- `rejected/` — Machine-readable rejection records and logs from failed candidate attempts
- `evidence/` — Baseline proof (`baseline.json`), Harbor schema (`harbor-task-schema.json`), `summary_matrix.md`, `variation_report.md`, `traceability/`, `model-usage.jsonl`, and `runs/`
- `docs/` — Technical explanation, manual fixes ledger, Phase 0 guide, and walkthrough demo script
- `vendor/click/` — Clean upstream clone pinned to `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`gitignored`)
