# Manual Fixes & Infrastructure Adjustments Ledger

All 5 accepted task packages in `tasks/` were generated and validated **100% automatically** by `python -m factory generate` without hand-editing any generated `instruction.md`, `test_feature.py`, `reference.patch`, or mutant patch.

The following infrastructure and pipeline-level fixes were made during development:

1. **Baseline & Task Dockerfile (`less` + `addopts`):**
   - Installed `less` in `Dockerfile.baseline` and `factory/packager.py` so Click's upstream `tests/test_utils/test_echo_via_pager.py` passes inside `python:3.13.9-slim`.
   - Kept Click's `pyproject.toml` `addopts = "-m 'not stress'"` intact (removing `-o addopts=` avoided running 31,000 high-iteration race-condition stress tests for >1 hour).
2. **Harbor `0.25.0` Separate Verifier (`factory/packager.py` & `factory/verifier.py`):**
   - Updated `tests/Dockerfile` in `packager.py` to copy `test.sh`, `test_feature.py`, `verify.py`, `fail_to_pass.json`, and `pass_to_pass.json` into `/tests/` and `chmod +x /tests/test.sh` (fixing `/tests/test.sh: No such file or directory` in `environment_mode = "separate"`).
   - Updated `verifier.py` to normalize `::test_...` nodeids to `/tests/test_feature.py::test_...`, aggregate parameterized upstream regression nodeids (`nodeid[...]`), and classify `pytest.raises` `Failed` outcomes as behavioral `assertion_failed`.
3. **Windows Host Compatibility (`harbor_runner.py`, `repo_indexer.py`, `patch_generator.py`):**
   - Auto-prepended Docker Desktop's `resources\bin` to subprocess `PATH` and staged tasks to a space-free temp folder when the host path contains spaces (`D:\innodata hackathon`).
   - Passed `-c safe.directory=*` and `-c core.autocrlf=false` to `git` and `--ignore-whitespace` in `solve.sh` so Windows-generated patches apply cleanly inside Linux `upstream.tar` containers.
4. **LLM Client & Retry Reliability (`llm_client.py`, `patch_generator.py`, `test_generator.py`, `mutator.py`, `__main__.py`):**
   - Added multi-provider `api_base` support, markdown code-fence / `{...}` JSON extraction, `REQ-x` normalization in `mutator.py`, `_focus_sources` AST extraction + whitespace/blank-line-tolerant matching in `patch_generator.py`, and stage-level retry caching with `failing_cases` / `stdout_tail` diagnostics.
