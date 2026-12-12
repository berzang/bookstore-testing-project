# Coverage Analysis

Command (run on one line):

```
python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml
```

Statement coverage = covered statements / total statements.
Branch coverage = covered branch outcomes / total branch outcomes.
The `Cover` column of the terminal report combines both
((covered statements + covered branches) / (statements + branches)) and is
therefore not used as either metric.

## 1. Results

| Measurement | Code | Tests | Statements | Branches | Evidence |
|-------------|------|-------|-----------:|---------:|----------|
| Before | original | starter suite (2 tests) | 30/50 = **60.0 %** | 11/26 = **42.3 %** | `evidence/01_baseline/` |
| After | original | expanded suite (74 tests) | 50/50 = **100 %** | 26/26 = **100 %** | `evidence/02_original_failures/` |
| After fixes | corrected (`f0531bc`) | expanded suite (74 tests) | 50/50 = **100 %** | 26/26 = **100 %** | `evidence/03_fixes/coverage_after_fixes.txt` |

"Cover" column for reference: before 54 % = (30 + 11) / (50 + 26);
after 100 %.

The statement and branch totals (50 and 26) are identical before and after
the fixes: each correction only changed a comparison operator
(DEF-01, DEF-02) or a comparison value (DEF-03), so no statement or
decision was added or removed.

Branch counts per file in the baseline: `pricing.py` has 8 decisions
(16 outcomes) and all 8 were partial (one outcome each), giving 8 covered;
`orders.py` has 5 decisions (10 outcomes), of which 3 were partial (3
covered) and 2 (in `ship` and `cancel`) were never reached (0 covered).
Total covered = 11.

## 2. Missed statements and branch outcomes in the baseline, and the tests that target them

The starter suite calls `shipping_fee(5000, False, False)` and places one
valid non-premium order of 4,000. Every decision therefore took only its
"false" outcome, and `ship`/`cancel` were never called.

| File:line (missed) | Missed branch outcome | Meaning | Targeted by |
|--------------------|-----------------------|---------|-------------|
| `pricing.py:3` | line 2 → true | negative subtotal (discount) | `test_discount_rate_negative_subtotal_raises[*]`, `test_order_total_negative_subtotal_raises` |
| `pricing.py:5` | line 4 → true | premium, ≥ 10,000 → 15 % | `test_discount_decision_table[R1, R2]`, `test_discount_boundaries[BV-D4, BV-D5]`, `test_order_total[BV-T3, BV-T4, BV-T6]` |
| `pricing.py:7` | line 6 → true | premium, < 10,000 → 10 % | `test_discount_decision_table[R5, R6]`, `test_discount_boundaries[BV-D2, BV-D3]`, `test_order_total[BV-T2]` |
| `pricing.py:9` | line 8 → true | coupon → 5 % | `test_discount_decision_table[R3, R7]`, `test_discount_boundaries[BV-D6]`, `test_order_total[BV-T5, BV-T7]` |
| `pricing.py:15` | line 14 → true | negative subtotal (shipping) | `test_shipping_fee_negative_subtotal_raises[*]` |
| `pricing.py:17` | line 16 → true | ≥ 15,000 → free | `test_shipping_decision_table[R1–R4]`, `test_shipping_boundaries[BV-S4, BV-S5]`, `test_order_total[BV-T6, BV-T7]` |
| `pricing.py:19` | line 18 → true | premium → 500 | `test_shipping_decision_table[R5, R6]`, `test_shipping_boundaries[BV-S6]`, `test_successful_order_stores_total[premium]` |
| `pricing.py:21` | line 20 → true | express → 1,500 | `test_shipping_decision_table[R7]`, `test_shipping_boundaries[BV-S7]`, `test_successful_order_stores_total[coupon-express]` |
| `orders.py:11` | line 10 → true | duplicate order ID | `test_duplicate_order_id_rejected_without_side_effects`, `test_invalid_transition_from_existing_order[ST-07, ST-10, ST-13]` |
| `orders.py:13` | line 12 → true | unknown SKU / quantity ≤ 0 / price ≤ 0 | `test_invalid_quantity_…[BV-Q1, BV-Q2]`, `test_invalid_unit_price_…[BV-U1, BV-U2]`, `test_unknown_sku_…`, `test_st02_place_invalid_from_none` |
| `orders.py:15` | line 14 → true | insufficient stock | `test_invalid_quantity_…[BV-Q6]`, `test_order_with_zero_stock_rejected` |
| `orders.py:23–26` | line 24 → true and false | `ship` never called | `test_st05_ship_placed_order` (false), `test_invalid_transition_…[ST-08, ST-11]` (true), `test_unknown_order_id_raises_key_error[ST-03]` |
| `orders.py:29–33` | line 30 → true and false | `cancel` never called | `test_st06_cancel_placed_order` (false), `test_invalid_transition_…[ST-12]` (true), `test_unknown_order_id_raises_key_error[ST-04]` |

Total missed in the baseline: 20 statements and 15 branch outcomes
(8 in `pricing.py`, 7 in `orders.py`). All are covered by the expanded
suite.

## 3. Remaining gaps

None: the expanded suite reaches 100 % statement and 100 % branch coverage
on the original code, so no additional coverage-driven tests were needed.

## 4. Coverage versus fault detection

With 100 % statement and branch coverage, 6 tests still fail on the
original code, exposing 3 defects. The defective lines (`pricing.py:4`,
`orders.py:14`) were already executed by the starter suite; executing a
line does not show a fault unless the test uses an input that makes the
wrong comparison produce a wrong result (here, the exact boundary values
10,000 and stock = quantity) and checks the result. Coverage measures what
code is executed, not whether its behaviour is verified.

After the three corrections, coverage is unchanged (100 % / 100 %) while
the number of failing tests dropped from 6 to 0. The coverage figures
could not distinguish the defective code from the corrected code; only
the test oracles (expected values from the requirements) could.
