# Online Bookstore testing project
Read the separate student project brief for the authoritative requirements and weekly tasks. Run commands from this directory using Python 3.12.

    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing

The supplied tests are only a starting point. Preserve the original implementation in Git before making changes. Do not treat the implementation as the specification.

## Run instructions

All commands are run from the repository root. They were used with
Python 3.12.16, pytest 8.4.2, pytest-cov 7.1.0 and coverage 7.18.0.

### Setup

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

On Windows, activate with `.venv\Scripts\activate`.

### Tests and coverage

    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing

Expected result: 76 tests pass, with 100 % statement and 100 % branch
coverage of `bookstore/`.

| File | Tests | Content |
|------|-------|---------|
| `tests/test_pricing.py` | 46 | Discount, shipping and order total (EP, BVA, decision table) |
| `tests/test_orders.py` | 28 | Stock, placing and cancelling orders (EP, BVA, state transitions) |
| `tests/test_starter.py` | 2 | Supplied starter tests, unchanged |

The original implementation is preserved as the Git tag `baseline-original`.

### Mutation testing

    python mutation/run_mutants.py --round 1
    python mutation/run_mutants.py --round 2
    python mutation/run_mutants.py --round 3
    python mutation/check_equivalence.py

- `run_mutants.py` applies each mutant to a temporary copy of the project,
  runs the starter suite (`tests/test_starter.py`) and the expanded suite
  (`tests/`) against it, and writes `results.md`, `results.csv` and the raw
  pytest output to `evidence/04_mutation/roundN/`. Round 1 uses mutants
  M01–M20; rounds 2 and 3 add M21–M26. The working tree is never modified;
  the script checks this with SHA-256 hashes.
- `check_equivalence.py` compares the original and mutated `pricing.py` over
  a large input domain to support the equivalence of M21 and M22, with M02
  and M06 as controls. It prints its result to the terminal.

### Flaky-test demonstration

    python flaky_demo/run_repeated.py before
    python flaky_demo/run_repeated.py after

Each command runs the two demo tests 10 times in random order (`--runs N`
changes the number) and writes the results to `evidence/06_flaky/`. The demo
files are not named `test_*.py`, so they are not part of the normal pytest
run or the CI run.

### Continuous integration

The workflow `.github/workflows/tests.yml` runs the tests with coverage on
every push and pull request and uploads `coverage.xml` as an artifact. The
logs of the three documented runs are in `evidence/05_ci/`.

## Repository layout

| Path | Content |
|------|---------|
| `bookstore/` | Implementation under test (corrected) |
| `tests/` | Final test suite |
| `mutation/` | Mutation and equivalence scripts |
| `flaky_demo/` | Order-dependent test before and after repair, and the repeat script |
| `docs/test_design.md` | Requirements, test design (EP, BVA, decision tables, state transitions) and traceability matrix |
| `docs/defect_reports.md` | Defect reports DEF-01 to DEF-03 and fix verification |
| `docs/coverage_analysis.md` | Statement and branch coverage calculations |
| `docs/mutation_analysis.md` | Mutation results, scores and equivalent mutants |
| `docs/ci_reliability.md` | Workflow inspection, three CI runs and flaky-test investigation |
| `evidence/01_baseline/` | Starter suite on the original implementation |
| `evidence/02_original_failures/` | Expanded suite on the original implementation |
| `evidence/03_fixes/` | Test results after each defect fix |
| `evidence/04_mutation/` | Mutation rounds 1–3 and equivalence check |
| `evidence/05_ci/` | CI run logs |
| `evidence/06_flaky/` | Flaky-test runs before and after repair |
