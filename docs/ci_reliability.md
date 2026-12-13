# CI and Reliability

Repository: https://github.com/berzang/bookstore-testing-project
(Actions tab: workflow "Bookstore tests").

## 1. Workflow inspection (`.github/workflows/tests.yml`)

The supplied workflow was used unchanged.

| Aspect | Workflow definition | Observed in the run logs |
|--------|---------------------|--------------------------|
| Trigger | `on: [push, pull_request]`: every push to any branch and every pull request | "Triggered via push" for all runs below |
| Runner | `runs-on: ubuntu-latest`, one job `test` | Runner image `ubuntu-26.04` |
| Checkout | `actions/checkout@v4` | |
| Python version | `actions/setup-python@v5`, `python-version: '3.12'` | Python 3.12.16 (same as the local environment) |
| Installation | `python -m pip install -r requirements.txt` (`pytest>=8,<9`, `pytest-cov>=5,<8`) | pytest 8.4.2, pytest-cov 7.1.0, coverage 7.18.0 (same as local) |
| Tests | `python -m pytest -v` | 76 tests collected; a failing test gives exit code 1 and fails the job |
| Coverage | `--cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml` | Terminal table in the log and `coverage.xml` |
| Artifact upload | `actions/upload-artifact@v4`, `if: always()`, name `coverage`, path `coverage.xml` | Uploaded in all three runs, including the failed run 2 |

Observations:

- **`if: always()`** makes the coverage report available even when the test
  step fails (confirmed in run 2).
- **Node.js 20 deprecation warning:** every run shows the annotation
  "Node.js 20 is deprecated … actions/checkout@v4, actions/setup-python@v5,
  actions/upload-artifact@v4 … forced to run on Node.js 24". It does not
  affect the results now, but the action versions will need updating.
- **Unpinned dependencies:** `requirements.txt` gives version ranges, so a
  future run may install different pytest/pytest-cov versions than the ones
  recorded here.
- **No coverage threshold** (`--cov-fail-under` is not used): a drop in
  coverage does not fail the build; only failing tests do.
- **Single environment:** one OS and one Python version (no matrix), and no
  dependency caching.

## 2. Three CI runs: green → temporary fault (red) → restored (green)

| Run | Run ID | Commit | Code | Result | Tests | Coverage (stmt / branch) |
|-----|--------|--------|------|--------|-------|--------------------------|
| 1 | [49149626317](https://github.com/berzang/bookstore-testing-project/actions/runs/49149626317) | `3f1f85e` | corrected application and full test suite | success | 76 passed | 100 % / 100 % |
| 2 | [49150309387](https://github.com/berzang/bookstore-testing-project/actions/runs/49150309387) | `d07e969` | temporary fault introduced | **failure** | **8 failed**, 68 passed | 100 % / 100 % |
| 3 | [49150750331](https://github.com/berzang/bookstore-testing-project/actions/runs/49150750331) | `8434f0b` | fault reverted (`git revert`) | success | 76 passed | 100 % / 100 % |

Evidence: `evidence/05_ci/run1_green_49149626317.log`,
`run2_red_49150309387.log`, `run3_green_49150750331.log`, `run_list.txt`,
and screenshots (run list, failed test step, restored run).

### 2.1 Temporary fault (run 2)

`bookstore/pricing.py:16`, free-shipping threshold:

```diff
-    if subtotal >= 15000:
+    if subtotal > 15000:
```

This violates S1 ("subtotal ≥ 15,000 → free shipping") only at the boundary
value 15,000. The fault was committed with the message "TEMPORARY FAULT for
CI demo … (will be reverted)" and pushed.

### 2.2 Log inspection (run 2)

The test step ended with `8 failed, 68 passed` and
`Process completed with exit code 1`, which marked the job and the run as
failed. Failing tests from the short test summary:

| Test | Call | Expected | Actual |
|------|------|---------:|-------:|
| `test_shipping_decision_table[R1]` | `shipping_fee(15000, True, True)` | 0 | 500 |
| `test_shipping_decision_table[R2]` | `shipping_fee(15000, True, False)` | 0 | 500 |
| `test_shipping_decision_table[R3]` | `shipping_fee(15000, False, True)` | 0 | 1500 |
| `test_shipping_decision_table[R4]` | `shipping_fee(15000, False, False)` | 0 | 1000 |
| `test_shipping_boundaries[BV-S4]` | `shipping_fee(15000, False, False)` | 0 | 1000 |
| `test_order_total[BV-T6]` | `order_total(15000, True, False, False)` | 12,750 | 13,250 |
| `test_order_total[BV-T7]` | `order_total(15000, False, True, False)` | 14,250 | 15,250 |
| `test_order_total[BV-T9]` | `order_total(15000, False, False, True)` | 15,000 | 16,500 |

- All eight failing tests use the boundary value 15,000 (decision-table
  rules R1–R4 and BVA cases). BV-S5 (15,001) and BV-S3 (14,999) still
  passed, as expected for an off-by-one fault.
- The failing set is exactly the set of tests that killed mutant M06 (the
  same change) in the mutation experiment (`docs/mutation_analysis.md`), so the
  CI result matched the prediction.
- Coverage in the failing run was still 100 % statement and branch: the
  fault was detected by the assertions, not by coverage.
- The `coverage` artifact was still uploaded (`if: always()`).

### 2.3 Restoration (run 3)

The fault was removed with `git revert HEAD` (commit `8434f0b`) and pushed.
`git diff 3f1f85e 8434f0b -- bookstore tests` is empty, so the restored code
is identical to the code of run 1. Run 3 passed with 76 tests and 100 %
coverage.

### 2.4 Earlier runs

The CI history also documents the defect-correction phase: run
48992278443 (original implementation with the expanded tests) failed, and
run 49006850789 (after the three defect fixes) passed. These runs show CI
confirming the corrections; the three runs above demonstrate detection of a
newly introduced regression.

## 3. Flaky-test investigation

_To be added._
