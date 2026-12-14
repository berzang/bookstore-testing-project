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

A flaky test is a test whose outcome changes between runs although the code
under test has not changed. The cause studied here is **order dependence**:
two tests that share mutable state, so the result depends on which test runs
first.

### 3.1 Setup

The demonstration is kept apart from the final suite in `flaky_demo/`:

| File | Purpose |
|------|---------|
| `flaky_demo/demo_before.py` | Two tests that share one module-level `SHOP = Bookstore({"A": 5})` |
| `flaky_demo/demo_after.py` | The same two tests, each receiving a fresh `Bookstore({"A": 5})` from a fixture |
| `flaky_demo/run_repeated.py` | Runs one version 10 times; before every run the order of the two tests is shuffled at random and passed to pytest explicitly (pytest keeps the command-line order) |

The two tests are:

- **place**: `test_place_order_returns_total`, which places order O1 for
  2 copies of A at 1,000 and expects a total of 3,000 (2,000 + standard
  shipping 1,000).
- **cancel-unknown**: `test_unknown_order_cancel_leaves_stock_unchanged`,
  which expects `cancel("UNKNOWN")` to raise `KeyError` and the stock to
  still be `{"A": 5}`.

The demo files are not named `test_*.py`, so the default pytest collection
(used locally and in CI) does not pick them up: `pytest --collect-only`
still reports 76 tests and none from `flaky_demo/`. The unstable test
therefore never enters the final suite or the CI runs.

Commands (from the repository root, virtual environment active):

```bash
python flaky_demo/run_repeated.py before
python flaky_demo/run_repeated.py after
```

Each command prints the run table and writes it to `evidence/06_flaky/`.

### 3.2 Before the repair (`evidence/06_flaky/before.txt`)

| Run | Order | Outcome | Failed test |
|-----|-------|---------|-------------|
| 1 | place → cancel-unknown | FAIL | cancel-unknown |
| 2 | place → cancel-unknown | FAIL | cancel-unknown |
| 3 | place → cancel-unknown | FAIL | cancel-unknown |
| 4 | place → cancel-unknown | FAIL | cancel-unknown |
| 5 | cancel-unknown → place | PASS | – |
| 6 | cancel-unknown → place | PASS | – |
| 7 | place → cancel-unknown | FAIL | cancel-unknown |
| 8 | cancel-unknown → place | PASS | – |
| 9 | cancel-unknown → place | PASS | – |
| 10 | place → cancel-unknown | FAIL | cancel-unknown |

**Result: 4/10 runs passed, 6 failed.** The code did not change between
runs; only the order did.

Root cause: every failure occurred with the order place → cancel-unknown,
and every pass with the opposite order. `SHOP` is created once when the
module is imported, so both tests use the same object. When place runs
first, it reduces the stock of A from 5 to 3 and stores order O1. The cancel
call in cancel-unknown still raises `KeyError` as specified, but its second
assertion then sees `{"A": 3}` instead of `{"A": 5}` and fails. When
cancel-unknown runs first, it sees the initial stock and passes, and place
is not affected by it. The failure is caused by the test design, not by a
defect in `Bookstore`.

### 3.3 Repair

The shared object was replaced by a pytest fixture, which builds a new
`Bookstore` for every test:

```diff
-SHOP = Bookstore({"A": 5})
+@pytest.fixture
+def shop():
+    return Bookstore({"A": 5})

-def test_place_order_returns_total():
-    assert SHOP.place("O1", "A", 2, 1_000) == 3_000
+def test_place_order_returns_total(shop):
+    assert shop.place("O1", "A", 2, 1_000) == 3_000

-def test_unknown_order_cancel_leaves_stock_unchanged():
+def test_unknown_order_cancel_leaves_stock_unchanged(shop):
     with pytest.raises(KeyError):
-        SHOP.cancel("UNKNOWN")
-    assert SHOP.stock == {"A": 5}
+        shop.cancel("UNKNOWN")
+    assert shop.stock == {"A": 5}
```

The assertions themselves are unchanged; only the source of the object
changed. The repair does not hide a problem (no retry, no skip, no relaxed
assertion): each test now starts from a known state.

### 3.4 After the repair (`evidence/06_flaky/after.txt`)

| Run | Order | Outcome |
|-----|-------|---------|
| 1 | cancel-unknown → place | PASS |
| 2 | place → cancel-unknown | PASS |
| 3 | place → cancel-unknown | PASS |
| 4 | place → cancel-unknown | PASS |
| 5 | place → cancel-unknown | PASS |
| 6 | place → cancel-unknown | PASS |
| 7 | cancel-unknown → place | PASS |
| 8 | cancel-unknown → place | PASS |
| 9 | cancel-unknown → place | PASS |
| 10 | cancel-unknown → place | PASS |

**Result: 10/10 runs passed.** Both orders occurred (5 times each),
including the order that failed every time before the repair.

### 3.5 Relation to the final suite

The final suite follows the same rule as the repaired demo: there is no
shared mutable state at module level. `tests/test_orders.py` obtains a new
`Bookstore` from the `shop` and `placed` fixtures (or creates one inside the
test), `tests/test_starter.py` creates one inside each test, and the pricing
functions are pure. As an extra check, the 76 tests were run locally in
reverse collection order and all passed. None of the CI runs in section 2
showed a result that changed without a code change: runs 1 and 3 (identical
code) both passed, and run 2 failed only because of the deliberate fault.

In CI, an order-dependent test is especially harmful: it can turn a build
red without any change in the product, or pass by luck and hide a real
problem, so developers stop trusting red builds. Isolating test state with
fixtures prevents this.
