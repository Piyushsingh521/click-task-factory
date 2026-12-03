# Walkthrough Demo Script (3–5 Minutes)

1. **Problem & Baseline (0:00–0:45)**
   - Show clean `pallets/click` `8.5.1` checkout (`evidence/baseline.json`, `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, `BSD-3-Clause`) and offline Docker `pytest` baseline (`2434 passed, 0 failed` in `17.39s`).
   - Run `python -m pytest tests_factory/` (`57 passed`).

2. **Automated Generation & Real Rejection Evidence (0:45–2:00)**
   - Show `factory/` architecture: 3-role blind isolation (`spec_generator.py` → `test_generator.py` & `patch_generator.py` → `mutator.py` → `harbor_runner.py`).
   - Open a real rejected attempt in `rejected/` (e.g., `mutant_survived` or `oracle` partial pass) to show the factory automatically rejects weak tests or incomplete patches.

3. **Task 1 Deep Dive (`conditional-option-requirements`) (2:00–3:15)**
   - Open `tasks/conditional-option-requirements/instruction.md`, `solution/reference.patch`, and `evidence/traceability/conditional-option-requirements.json`.
   - Show `nop = 0.0` (`F 0/15, R 2/2`), `oracle = 1.0` (`F 15/15, R 2/2`), and 4 caught mutants (`0.933`, `0.933`, `0.867`, `0.533` with `R 2/2`).

4. **5-Axis Matrix & Fresh Replay (3:15–4:30)**
   - Show `evidence/summary_matrix.md` and `evidence/variation_report.md` across all 5 distinct Click axes.
   - Run `python -m factory replay --tasks-dir tasks` (or show its output) confirming identical `nop = 0.0` and `oracle = 1.0` across all 5 tasks in fresh Docker containers.
