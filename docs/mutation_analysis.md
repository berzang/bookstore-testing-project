# Mutation Analysis

## 1. Procedure

- **Baseline:** corrected implementation (all three defects fixed, commit
  `f0531bc` code) with a passing suite. Before each round the script runs
  both suites on the unmutated code and aborts unless both pass.
- **Mutants:** single textual changes to one line, using relational,
  arithmetic, Boolean and constant replacement operators. The list is fixed in
  `mutation/run_mutants.py` (`MUTANTS`, `ROUND2_MUTANTS`).
- **Application and restoration:** for every mutant a fresh temporary copy of
  `bookstore/` and `tests/` is created, the change is applied to that copy
  only, both suites are run, and the copy is deleted. The script checks that
  the tests import the copied package, and compares SHA-256 hashes of the
  real `bookstore/*.py` and `tests/*.py` before and after the run. No mutant
  was ever present in the working tree or committed.
- **Suites compared on the same mutants:**
  - *starter suite*: `tests/test_starter.py` (2 tests);
  - *expanded suite*: `tests/` (starter tests plus the systematic tests:
    74 tests in rounds 1–2, 76 in round 3).
- **Outcome per suite:** `killed` (at least one test fails), `survived` (all
  pass), `invalid` (collection/import error), `timeout` (> 30 s). Equivalence
  is decided manually (Section 4), never assumed from survival.
- **Environment:** Python 3.12.16, pytest 8.4.2.

Commands (repository root, virtual environment active):

```
python mutation/run_mutants.py --round 1
python mutation/run_mutants.py --round 2
python mutation/run_mutants.py --round 3
python mutation/check_equivalence.py
```

| Round | Date / code | Mutants | Expanded suite | Evidence |
|-------|-------------|--------:|----------------|----------|
| 1 | 2026-12-13, commit `083bcab` | M01–M20 | 74 tests | `evidence/04_mutation/round1/` |
| 2 | 2026-12-13, commit `083bcab` | M01–M26 | 74 tests | `evidence/04_mutation/round2/` |
| 3 | 2026-12-13, `083bcab` + BV-T8, BV-T9 (uncommitted at run time, committed with this document) | M01–M26 | 76 tests | `evidence/04_mutation/round3/` |

Each round folder contains `results.md` (table with all killing tests),
`results.csv`, `console.txt` and `raw/` (full pytest output of every
mutant/suite run). Rounds 1 and 2 produced identical outcomes and identical
killing-test lists for M01–M20, so the experiment is reproducible.

## 2. Mutants and results (final round 3)

`order[x]` = `test_successful_order_stores_total[x]`; DT = decision-table
test; ST/BV IDs are parameter IDs from `docs/test_design.md`.

| ID | File:line | Operator | Original → mutated | Starter | Expanded | # killing tests | Killing tests (expanded suite) |
|----|-----------|----------|--------------------|---------|----------|---:|--------------------------------|
| M01 | `pricing.py:2` | relational | `subtotal < 0` → `subtotal <= 0` | survived | killed | 4 | BV-D2, BV-D6, BV-D7, BV-T1 |
| M02 | `pricing.py:4` | relational | `subtotal >= 10000` → `subtotal > 10000` | survived | killed | 4 | discount DT R1, R2; BV-D4; BV-T3 |
| M03 | `pricing.py:4` | Boolean | `premium and …` → `premium or …` | survived | killed | 11 | discount DT R3–R6; BV-D2, BV-D3; BV-T2, BV-T7, BV-T8, BV-T9; order[premium] |
| M04 | `pricing.py:5` | constant | `return 15` → `return 10` | survived | killed | 7 | discount DT R1, R2; BV-D4, BV-D5; BV-T3, BV-T4, BV-T6 |
| M05 | `pricing.py:8` | Boolean | `if coupon:` → `if not coupon:` | survived | killed | 12 | discount DT R3, R4, R7, R8; BV-D6, BV-D7; BV-T5, BV-T7, BV-T8, BV-T9; order[standard], order[coupon-express] |
| M06 | `pricing.py:16` | relational | `subtotal >= 15000` → `subtotal > 15000` | survived | killed | 8 | shipping DT R1–R4; BV-S4; BV-T6, BV-T7, BV-T9 |
| M07 | `pricing.py:16` | constant | `>= 15000` → `>= 10000` | survived | killed | 10 | shipping DT R5–R8; BV-S3, BV-S6, BV-S7; BV-T3, BV-T4, BV-T8 |
| M08 | `pricing.py:19` | constant | `return 500` → `return 1500` | survived | killed | 7 | shipping DT R5, R6; BV-S6; BV-T2, BV-T3, BV-T4; order[premium] |
| M09 | `pricing.py:22` | constant | `return 1000` → `return 1500` | **killed** | killed | 8 | shipping DT R8; BV-S2, BV-S3; BV-T1, BV-T5; BV-U3; order[standard]; `test_standard_shipping` |
| M10 | `pricing.py:26` | arithmetic | `// 100` → `/ 100` | survived | killed | 3 | BV-T2, BV-T4, BV-T5 |
| M11 | `pricing.py:27` | arithmetic | `subtotal - discount` → `subtotal + discount` | survived | killed | 8 | BV-T2 – BV-T7; order[premium], order[coupon-express] |
| M12 | `orders.py:10` | Boolean | `order_id in self.orders` → `order_id not in self.orders` | **killed** | killed | 9 | BV-Q3, BV-Q4, BV-Q5; BV-U3; order[*]; ST-01; `test_order_reduces_stock` |
| M13 | `orders.py:12` | Boolean | `… or quantity <= 0` → `… and quantity <= 0` | survived | killed | 3 | BV-Q2; unknown SKU; ST-02 |
| M14 | `orders.py:12` | relational | `quantity <= 0` → `quantity < 0` | survived | killed | 2 | BV-Q2; ST-02 |
| M15 | `orders.py:12` | relational | `unit_price <= 0` → `unit_price < 0` | survived | killed | 1 | BV-U2 |
| M16 | `orders.py:14` | relational | `quantity > self.stock[sku]` → `>=` | survived | killed | 1 | BV-Q5 |
| M17 | `orders.py:17` | arithmetic | `-= quantity` → `+= quantity` | **killed** | killed | 18 | BV-Q3–Q5; BV-U3; order[*]; ST-01, ST-05, ST-06, ST-07 – ST-13; `test_order_reduces_stock` |
| M18 | `orders.py:24` | relational | `!= 'PLACED'` → `== 'PLACED'` (ship) | survived | killed | 5 | ST-05, ST-08, ST-09, ST-10, ST-11 |
| M19 | `orders.py:30` | relational | `!= 'PLACED'` → `== 'PLACED'` (cancel) | survived | killed | 5 | ST-06, ST-09, ST-11, ST-12, ST-13 |
| M20 | `orders.py:32` | arithmetic | `+= order['quantity']` → `-=` | survived | killed | 4 | ST-06, ST-11, ST-12, ST-13 |
| M21 | `pricing.py:8` | Boolean | `if coupon:` → `if coupon or premium:` | survived | survived | 0 | — (**equivalent**, Section 4) |
| M22 | `pricing.py:20` | Boolean | `if express:` → `if express or premium:` | survived | survived | 0 | — (**equivalent**, Section 4) |
| M23 | `pricing.py:27` | constant | `shipping_fee(…, express)` → `shipping_fee(…, False)` | survived | killed | 2 | order[coupon-express]; BV-T8 |
| M24 | `pricing.py:26` | constant | `discount_rate(…, coupon)` → `discount_rate(…, False)` | survived | killed | 3 | BV-T5, BV-T7; order[coupon-express] |
| M25 | `orders.py:16` | arithmetic | `quantity * unit_price` → `quantity + unit_price` | survived | killed | 4 | BV-U3; order[standard], order[premium], order[coupon-express] |
| M26 | `orders.py:26` | constant | `'SHIPPED'` → `'CANCELLED'` | survived | killed | 4 | ST-05, ST-08, ST-09, ST-10 |

Operators used: relational 8, constant 7, Boolean 6, arithmetic 5. No mutant
was invalid or timed out.

## 3. Mutation scores

Mutation score = killed / (killed + non-equivalent survived) × 100.
Equivalent, invalid and timeout mutants are excluded and reported separately.
(The `results.md` files show a *provisional* score computed before the
equivalence review, which counts M21 and M22 as survived.)

| Round | Suite | Killed | Survived (non-equiv.) | Equivalent | Invalid | Timeout | Score |
|-------|-------|-------:|----------------------:|-----------:|--------:|--------:|------:|
| 1 | starter | 3 | 17 | 0 | 0 | 0 | 3/20 = **15.0 %** |
| 1 | expanded (74) | 20 | 0 | 0 | 0 | 0 | 20/20 = **100 %** |
| 2 | starter | 3 | 21 | 2 | 0 | 0 | 3/24 = **12.5 %** |
| 2 | expanded (74) | 24 | 0 | 2 | 0 | 0 | 24/24 = **100 %** |
| 3 | starter | 3 | 21 | 2 | 0 | 0 | 3/24 = **12.5 %** |
| 3 | expanded (76) | 24 | 0 | 2 | 0 | 0 | 24/24 = **100 %** |

## 4. Equivalent mutants

**M21** (`pricing.py:8`, `if coupon:` → `if coupon or premium:`). Line 8 is
reached only when line 6 (`if premium: return 10`) was false, i.e. when
`premium` is falsy. Lines 4 and 6 return for every truthy `premium`, so at
line 8 `coupon or premium` always has the same truth value as `coupon`. No
input can make the mutant behave differently.

**M22** (`pricing.py:20`, `if express:` → `if express or premium:`). Same
argument: line 18 (`if premium: return 500`) returns for every truthy
`premium`, so at line 20 `premium` is falsy and `express or premium` equals
`express`.

**Supporting check** (`mutation/check_equivalence.py`,
`evidence/04_mutation/equivalence_check.txt`): the original and mutated
`pricing.py` were compared on every subtotal from −1 to 30,000 with all 8
flag combinations, for `discount_rate`, `shipping_fee` and `order_total`
(720,048 calls per mutant), comparing return values and exception types.

| Mutant | Role | Calls compared | Differences |
|--------|------|---------------:|------------:|
| M21 | equivalence candidate | 720,048 | **0** |
| M22 | equivalence candidate | 720,048 | **0** |
| M02 | control (known non-equivalent) | 720,048 | 8 (e.g. `discount_rate(10000, True, False)`: 15 vs 10) |
| M06 | control (known non-equivalent) | 720,048 | 16 (e.g. `shipping_fee(15000, False, False)`: 0 vs 1000) |

The controls show that the check does detect a one-value boundary change.
The exhaustive check covers a bounded domain; the control-flow argument above
covers all inputs.

## 5. Additional tests designed from the mutation results

After round 2 the expanded suite had no surviving non-equivalent mutant.
However, M23 (the express flag is ignored when `order_total` computes the
shipping fee) was killed by only one test, `order[coupon-express]` in
`test_orders.py`; none of the `order_total` boundary tests used express
shipping. Two boundary tests were added to `test_order_total`
(requirements S1, S3, T1):

| ID | Call | Expected |
|----|------|---------:|
| BV-T8 | `order_total(14999, False, False, True)` | 16,499 |
| BV-T9 | `order_total(15000, False, False, True)` | 15,000 |

Round 3 results (76 tests, all passing on the baseline):

- M23 is now killed by 2 tests (BV-T8 added).
- BV-T8/BV-T9 also kill M03, M05, M06 and M07 (11, 12, 8 and 10 killing
  tests instead of 9, 10, 7 and 9).
- No outcome changed; the score stays 100 %.

## 6. Starter suite versus expanded suite

- The starter suite kills only M09 (standard shipping fee constant), M12
  (duplicate check inverted, every order rejected) and M17 (stock increased
  instead of decreased). It never calls `discount_rate` with a non-zero rate,
  never uses a boundary value and never calls `ship` or `cancel`.
- M02 and M16 are the original defects DEF-01 and DEF-02 reintroduced. The
  starter suite executes both lines but does not kill either mutant; the
  expanded suite kills them only through the exact boundary values (BV-D4 /
  discount DT R1, R2 / BV-T3 for M02; BV-Q5 alone for M16).
- Several mutants are killed by a single boundary test: M15 only by BV-U2
  (price 0), M16 only by BV-Q5 (quantity = stock), M14 only by BV-Q2 and
  ST-02 (quantity 0), M10 only by the rounding tests BV-T2, BV-T4, BV-T5.
  Removing those boundary tests would leave the mutants alive.
- State-transition tests ST-05 – ST-13 are the only tests that kill M18,
  M19, M20 and M26.

## 7. Coverage versus mutation score

| Suite | Code | Statement cov. | Branch cov. | Mutation score |
|-------|------|---------------:|------------:|---------------:|
| starter (2 tests) | corrected | 60.0 %¹ | 42.3 %¹ | 12.5 % |
| expanded (74) | original, 3 defects | 100 % | 100 % | — (6 tests fail) |
| expanded (76) | corrected | 100 % | 100 % | 100 % |

¹ Measured on the corrected code
(`evidence/04_mutation/starter_coverage_corrected.txt`): 50 statements,
20 missed; 26 branch outcomes, 11 covered. The per-file figures are identical
to the baseline on the original code (`evidence/01_baseline/`), because the
corrections change only comparison operators/values on paths the starter
tests take in the same direction.

- Coverage shows whether code is executed; the mutation score shows whether
  the tests detect a change in its behaviour. The starter suite executes
  60 % of statements but detects only 12.5 % of the mutants.
- Full coverage did not guarantee fault detection: with 100 % statement and
  branch coverage the original code still contained three defects, which only
  boundary-value and state-transition oracles revealed.
- The equivalent mutants M21 and M22 are on covered lines and change the
  code, but no test can kill them; a 100 % mutation score is only meaningful
  after equivalent mutants are excluded with justification.

## 8. Limitations

- The 26 mutants were selected manually; they cover every decision, constant
  and arithmetic expression in the two modules, but not every possible
  mutation (e.g. no statement deletion or exception-type mutants).
- Only first-order (single-change) mutants were used.
- The exhaustive equivalence check covers subtotals −1 … 30,000; the
  argument for all other values is the control-flow reasoning in Section 4.
