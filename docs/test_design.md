# Test Design — Online Bookstore

Working notes for Phase A (systematic test design). The test oracle is
Section 4 of the project brief ("Authoritative functional requirements"),
not the supplied implementation.

## 1. Requirements and identifiers

Each requirement sentence from Section 4 is split into individually testable
items. Every test and table row refers to one or more of these IDs.

### 1.1 Pricing (`bookstore/pricing.py`)

| ID | Requirement |
|----|-------------|
| P1 | A negative subtotal raises `ValueError`. A subtotal of 0 is valid. |
| D1 | Premium customer, subtotal ≥ 10,000 → 15 % discount. |
| D2 | Premium customer, subtotal < 10,000 → 10 % discount. |
| D3 | Non-premium customer with coupon → 5 % discount. |
| D4 | Non-premium customer without coupon → 0 % discount. |
| D5 | Premium and coupon discounts do not stack (premium rate applies). |
| S1 | Subtotal ≥ 15,000 → free shipping (0). |
| S2 | Subtotal < 15,000, premium → shipping 500. |
| S3 | Subtotal < 15,000, non-premium, express → shipping 1,500. |
| S4 | Subtotal < 15,000, non-premium, not express → shipping 1,000. |
| T1 | Order total = subtotal − discount + shipping. |
| T2 | The discount amount is rounded down to whole cents. |
| T3 | Shipping eligibility is based on the original (pre-discount) subtotal. |

### 1.2 Inventory and order lifecycle (`bookstore/orders.py`)

| ID | Requirement |
|----|-------------|
| O1 | A new order requires a unique order ID. |
| O2 | A new order requires an existing SKU. |
| O3 | A new order requires a positive quantity. |
| O4 | A new order requires a positive unit price. |
| O5 | A new order requires sufficient stock; ordering exactly the available stock is permitted. |
| O6 | An invalid order raises `ValueError` and changes neither inventory nor orders. |
| O7 | A successful order decreases stock by its quantity, stores its calculated total and enters `PLACED` status. |
| L1 | Only `PLACED` orders can be shipped or cancelled. |
| L2 | Shipping changes status to `SHIPPED` without changing stock. |
| L3 | Cancellation changes status to `CANCELLED` and restores the reserved stock exactly once. |
| L4 | `SHIPPED` and `CANCELLED` are terminal; an invalid transition raises `ValueError` and changes neither state nor inventory. |
| L5 | Shipping or cancelling an unknown order ID raises `KeyError`. |

### 1.3 Scope assumptions

Taken from Section 4: monetary values are integer cents; flags are Booleans;
quantities and prices are integers; order IDs and SKUs are strings; initial
stock quantities are nonnegative integers. Other input types (e.g. floats,
`None`, strings for quantities) are outside the required scope, so invalid
partitions below consist only of out-of-range values of the correct type.

## 2. Equivalence partitioning (EP)

Notation: **V** = valid partition, **I** = invalid partition.

### 2.1 Subtotal — discount rate (`discount_rate`)

| Partition | Range / condition | Expected | Req. |
|-----------|-------------------|----------|------|
| EP-D-I1 | subtotal < 0 (any flags) | `ValueError` | P1 |
| EP-D-V1 | premium, 0 ≤ subtotal ≤ 9,999 | 10 % | D2 |
| EP-D-V2 | premium, subtotal ≥ 10,000 | 15 % | D1 |
| EP-D-V3 | non-premium, coupon, subtotal ≥ 0 | 5 % | D3 |
| EP-D-V4 | non-premium, no coupon, subtotal ≥ 0 | 0 % | D4 |
| EP-D-V5 | premium and coupon (both subtotal ranges) | same as V1 / V2 | D5 |

For non-premium customers the subtotal value does not change the rate, so
V3 and V4 are each a single partition over subtotal ≥ 0.

### 2.2 Subtotal — shipping fee (`shipping_fee`)

| Partition | Range / condition | Expected | Req. |
|-----------|-------------------|----------|------|
| EP-S-I1 | subtotal < 0 (any flags) | `ValueError` | P1 |
| EP-S-V1 | subtotal ≥ 15,000 (any flags) | 0 | S1 |
| EP-S-V2 | 0 ≤ subtotal ≤ 14,999, premium (express irrelevant) | 500 | S2 |
| EP-S-V3 | 0 ≤ subtotal ≤ 14,999, non-premium, express | 1,500 | S3 |
| EP-S-V4 | 0 ≤ subtotal ≤ 14,999, non-premium, not express | 1,000 | S4 |

### 2.3 Discount rounding (`order_total`)

| Partition | Condition | Expected | Req. |
|-----------|-----------|----------|------|
| EP-R-V1 | subtotal × rate divisible by 100 | exact discount | T1, T2 |
| EP-R-V2 | subtotal × rate not divisible by 100 | discount rounded down | T2 |

### 2.4 Order placement (`Bookstore.place`)

| Input | Valid partition(s) | Invalid partition(s) | Req. |
|-------|--------------------|----------------------|------|
| order ID | not yet used (EP-O-V1) | already used (EP-O-I1) | O1, O6 |
| SKU | present in stock (EP-O-V2) | not present (EP-O-I2) | O2, O6 |
| quantity | 1 ≤ q ≤ stock[sku] (EP-O-V3) | q ≤ 0 (EP-O-I3); q > stock[sku] (EP-O-I4) | O3, O5, O6 |
| unit price | p ≥ 1 (EP-O-V4) | p ≤ 0 (EP-O-I5) | O4, O6 |
| initial stock | stock ≥ 1 (EP-O-V5) | — (stock = 0 is valid input, but every positive quantity then falls in EP-O-I4) | O5 |

### 2.5 Ship / cancel target (`Bookstore.ship`, `Bookstore.cancel`)

| Input | Valid partition | Invalid partition | Req. |
|-------|-----------------|-------------------|------|
| order ID | known order (EP-L-V1) | unknown order (EP-L-I1) → `KeyError` | L5 |
| order status | `PLACED` (EP-L-V2) | `SHIPPED`, `CANCELLED` (EP-L-I2) → `ValueError` | L1, L4 |

Status partitions are refined in the state-transition table (Section 5).

## 3. Boundary value analysis (BVA)

For each boundary the values just below, on and just above are tested
(integer cents / integer units, so the step is 1).

### 3.1 Discount threshold (10,000) and lower bound (0)

| ID | subtotal | premium | coupon | Expected rate | Req. |
|----|---------:|:-------:|:------:|--------------:|------|
| BV-D1 | −1 | F | F | `ValueError` | P1 |
| BV-D2 | 0 | T | F | 10 % | P1, D2 |
| BV-D3 | 9,999 | T | F | 10 % | D2 |
| BV-D4 | 10,000 | T | F | 15 % | D1 |
| BV-D5 | 10,001 | T | F | 15 % | D1 |
| BV-D6 | 0 | F | T | 5 % | P1, D3 |
| BV-D7 | 0 | F | F | 0 % | P1, D4 |

### 3.2 Free-shipping threshold (15,000) and lower bound (0)

| ID | subtotal | premium | express | Expected fee | Req. |
|----|---------:|:-------:|:-------:|-------------:|------|
| BV-S1 | −1 | F | F | `ValueError` | P1 |
| BV-S2 | 0 | F | F | 1,000 | P1, S4 |
| BV-S3 | 14,999 | F | F | 1,000 | S4 |
| BV-S4 | 15,000 | F | F | 0 | S1 |
| BV-S5 | 15,001 | F | F | 0 | S1 |
| BV-S6 | 14,999 | T | F | 500 | S2 |
| BV-S7 | 14,999 | F | T | 1,500 | S3 |

### 3.3 Order total at boundaries (rounding and original-subtotal rule)

Expected values are computed from the requirements only:
total = subtotal − ⌊subtotal × rate / 100⌋ + shipping.

| ID | subtotal | premium | coupon | express | discount | shipping | Expected total | Req. |
|----|---------:|:-------:|:------:|:-------:|---------:|---------:|---------------:|------|
| BV-T1 | 0 | F | F | F | 0 | 1,000 | 1,000 | P1, T1 |
| BV-T2 | 9,999 | T | F | F | 999 (999.9↓) | 500 | 9,500 | D2, T2 |
| BV-T3 | 10,000 | T | F | F | 1,500 | 500 | 9,000 | D1, T1 |
| BV-T4 | 10,001 | T | F | F | 1,500 (1,500.15↓) | 500 | 9,001 | D1, T2 |
| BV-T5 | 999 | F | T | F | 49 (49.95↓) | 1,000 | 1,950 | D3, T2 |
| BV-T6 | 15,000 | T | F | F | 2,250 | 0 | 12,750 | S1, T3 |
| BV-T7 | 15,000 | F | T | F | 750 | 0 | 14,250 | S1, T3 |
| BV-T8 | 14,999 | F | F | T | 0 | 1,500 | 16,499 | S3, T1 |
| BV-T9 | 15,000 | F | F | T | 0 | 0 | 15,000 | S1, T1 |

BV-T6 and BV-T7 check T3: the discounted amount is below 15,000, but
shipping must still be free because eligibility uses the original subtotal.

BV-T8 and BV-T9 were added after mutation round 2 (see
`docs/mutation_analysis.md`): mutant M23, which ignores the express flag in
`order_total`, was killed by only one test in `test_orders.py`, and no
`order_total` test used express shipping.

### 3.4 Quantity versus stock (stock of SKU `A` = 5)

| ID | quantity | Expected | Stock after | Req. |
|----|---------:|----------|------------:|------|
| BV-Q1 | −1 | `ValueError` | 5 | O3, O6 |
| BV-Q2 | 0 | `ValueError` | 5 | O3, O6 |
| BV-Q3 | 1 | order placed | 4 | O3, O7 |
| BV-Q4 | 4 | order placed | 1 | O5, O7 |
| BV-Q5 | 5 | order placed (exactly available stock) | 0 | O5, O7 |
| BV-Q6 | 6 | `ValueError` | 5 | O5, O6 |
| BV-Q7 | 1 with stock = 0 | `ValueError` | 0 | O5, O6 |

### 3.5 Unit price

| ID | unit price | Expected | Req. |
|----|-----------:|----------|------|
| BV-U1 | −1 | `ValueError`, no state change | O4, O6 |
| BV-U2 | 0 | `ValueError`, no state change | O4, O6 |
| BV-U3 | 1 | order placed | O4, O7 |

## 4. Decision tables

Each table uses the threshold condition and two Boolean flags (2³ = 8 rules).
Negative subtotals are handled separately (Section 4.3), so every rule below
assumes subtotal ≥ 0. Symbols: **Y** = true, **N** = false, **–** = don't care.

Test values per rule: for the threshold condition, **Y** uses the threshold
itself and **N** uses the value one below it (boundaries from Section 3), so
every rule also exercises the boundary.

### 4.1 Discount rate — complete table

| Condition / Action | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| C1: subtotal ≥ 10,000 | Y | Y | Y | Y | N | N | N | N |
| C2: premium | Y | Y | N | N | Y | Y | N | N |
| C3: coupon | Y | N | Y | N | Y | N | Y | N |
| **A: discount rate** | 15 % | 15 % | 5 % | 0 % | 10 % | 10 % | 5 % | 0 % |
| Requirement | D1, D5 | D1 | D3 | D4 | D2, D5 | D2 | D3 | D4 |
| Test subtotal | 10,000 | 10,000 | 10,000 | 10,000 | 9,999 | 9,999 | 9,999 | 9,999 |

### 4.2 Discount rate — reduced table

| Condition / Action | DR1 | DR2 | DR3 | DR4 |
|---|:-:|:-:|:-:|:-:|
| C1: subtotal ≥ 10,000 | Y | N | – | – |
| C2: premium | Y | Y | N | N |
| C3: coupon | – | – | Y | N |
| **A: discount rate** | 15 % | 10 % | 5 % | 0 % |
| Merges complete rules | R1, R2 | R5, R6 | R3, R7 | R4, R8 |

Justification of the reductions:

- **C3 is don't-care when C2 = Y** (DR1, DR2): premium and coupon discounts do
  not stack (D5), so the coupon cannot change a premium customer's rate.
  R1/R2 and R5/R6 have identical actions and differ only in C3.
- **C1 is don't-care when C2 = N** (DR3, DR4): the non-premium requirements
  (D3, D4) do not depend on the subtotal. R3/R7 and R4/R8 have identical
  actions and differ only in C1.
- No further merge is possible: every remaining pair of rules has a
  different action.

Although the reduced table needs only four tests, all eight complete rules
are implemented as tests. Testing the merged rules separately verifies the
don't-care assumptions themselves, e.g. that a coupon really has no effect
for premium customers (D5).

### 4.3 Negative subtotal (handled separately)

| Condition / Action | N1 |
|---|:-:|
| subtotal < 0 | Y |
| premium, coupon, express | – |
| **A: `discount_rate` and `shipping_fee`** | raise `ValueError` |
| Requirement | P1 |

### 4.4 Shipping fee — complete table

| Condition / Action | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| C1: subtotal ≥ 15,000 | Y | Y | Y | Y | N | N | N | N |
| C2: premium | Y | Y | N | N | Y | Y | N | N |
| C3: express | Y | N | Y | N | Y | N | Y | N |
| **A: shipping fee** | 0 | 0 | 0 | 0 | 500 | 500 | 1,500 | 1,000 |
| Requirement | S1 | S1 | S1 | S1 | S2 | S2 | S3 | S4 |
| Test subtotal | 15,000 | 15,000 | 15,000 | 15,000 | 14,999 | 14,999 | 14,999 | 14,999 |

### 4.5 Shipping fee — reduced table

| Condition / Action | SR1 | SR2 | SR3 | SR4 |
|---|:-:|:-:|:-:|:-:|
| C1: subtotal ≥ 15,000 | Y | N | N | N |
| C2: premium | – | Y | N | N |
| C3: express | – | – | Y | N |
| **A: shipping fee** | 0 | 500 | 1,500 | 1,000 |
| Merges complete rules | R1–R4 | R5, R6 | R7 | R8 |

Justification of the reductions:

- **C2 and C3 are don't-care when C1 = Y** (SR1): S1 makes shipping free for
  every subtotal ≥ 15,000 regardless of flags; R1–R4 share the same action.
- **C3 is don't-care when C1 = N and C2 = Y** (SR2): S2 gives premium
  customers 500 below the threshold; the express fee (S3) applies only to
  non-premium customers. R5/R6 share the same action.
- R7 and R8 cannot be merged: express changes the fee (S3 vs S4).

As for discounts, all eight complete rules are implemented as tests so that
each don't-care assumption is checked.

## 5. State-transition table

### 5.1 States and events

- **States** of a given order ID: `NONE` (ID not stored in `orders`),
  `PLACED`, `SHIPPED`, `CANCELLED`. `SHIPPED` and `CANCELLED` are terminal (L4).
- **Events**: `place(id, …)` with valid or invalid arguments, `ship(id)`,
  `cancel(id)`.

```
                 place (valid)
   NONE  ───────────────────────►  PLACED
                                  │      │
                         ship     │      │  cancel
                                  ▼      ▼
                             SHIPPED   CANCELLED
                            (terminal) (terminal)
```

### 5.2 State/event matrix

Each cell shows the next state; `✗` marks an invalid transition, with the
expected exception in brackets. Invalid transitions must leave state, stock
and orders unchanged.

| Current state \ Event | place(valid) | place(invalid) | ship | cancel |
|---|---|---|---|---|
| `NONE` | `PLACED` | ✗ [`ValueError`] | ✗ [`KeyError`] | ✗ [`KeyError`] |
| `PLACED` | ✗ [`ValueError`, duplicate ID] | ✗ [`ValueError`] | `SHIPPED` | `CANCELLED` |
| `SHIPPED` | ✗ [`ValueError`, duplicate ID] | ✗ [`ValueError`] | ✗ [`ValueError`] | ✗ [`ValueError`] |
| `CANCELLED` | ✗ [`ValueError`, duplicate ID] | ✗ [`ValueError`] | ✗ [`ValueError`] | ✗ [`ValueError`] |

Note: a cancelled or shipped order keeps its ID in `orders`, so re-using
that ID is still a duplicate (O1).

### 5.3 Transition test cases

Setup for every case: a fresh `Bookstore({'A': 5})`; "placed order" means
`place('O1', 'A', 2, 1000)` succeeded (stock 5 → 3).

| ID | Start state | Event | Expected result | Expected state | Expected stock of `A` | Req. |
|----|-------------|-------|-----------------|----------------|----------------------:|------|
| ST-01 | `NONE` | place valid | returns total | `PLACED` | 3 | O7 |
| ST-02 | `NONE` | place invalid (e.g. quantity 0) | `ValueError` | `NONE` (no entry) | 5 | O6 |
| ST-03 | `NONE` | ship unknown ID | `KeyError` | `NONE` | 5 | L5 |
| ST-04 | `NONE` | cancel unknown ID | `KeyError` | `NONE` | 5 | L5 |
| ST-05 | `PLACED` | ship | no error | `SHIPPED` | 3 (unchanged) | L1, L2 |
| ST-06 | `PLACED` | cancel | no error | `CANCELLED` | 5 (restored) | L1, L3 |
| ST-07 | `PLACED` | place same ID | `ValueError` | `PLACED` | 3 | O1, O6 |
| ST-08 | `SHIPPED` | ship | `ValueError` | `SHIPPED` | 3 | L4 |
| ST-09 | `SHIPPED` | cancel | `ValueError` | `SHIPPED` | 3 (not restored) | L1, L4 |
| ST-10 | `SHIPPED` | place same ID | `ValueError` | `SHIPPED` | 3 | O1, O6 |
| ST-11 | `CANCELLED` | ship | `ValueError` | `CANCELLED` | 5 | L1, L4 |
| ST-12 | `CANCELLED` | cancel | `ValueError` | `CANCELLED` | 5 (restored only once) | L3, L4 |
| ST-13 | `CANCELLED` | place same ID | `ValueError` | `CANCELLED` | 5 | O1, O6 |

The "place invalid" event from non-`NONE` states is covered by the
duplicate-ID cases (ST-07, ST-10, ST-13), because any `place` with an
existing ID is invalid.

## 6. Traceability matrix

Test locations: functions named `test_discount_*`, `test_shipping_*`,
`test_order_total*` are in `tests/test_pricing.py`; all other functions are
in `tests/test_orders.py`, except those marked *(starter)*, which are in
`tests/test_starter.py`. Values in brackets are pytest parameter IDs; `*`
means all parameter sets of that test.

### 6.1 Requirement → design items → tests

| Req. | Design items | Automated tests | Defect found |
|------|--------------|-----------------|--------------|
| P1 | EP-D-I1, EP-S-I1, N1, BV-D1, BV-S1 (invalid); BV-D2, BV-D6, BV-D7, BV-S2, BV-T1 (0 is valid) | `test_discount_rate_negative_subtotal_raises[*]`, `test_shipping_fee_negative_subtotal_raises[*]`, `test_order_total_negative_subtotal_raises`, `test_discount_boundaries[BV-D2, BV-D6, BV-D7]`, `test_shipping_boundaries[BV-S2]`, `test_order_total[BV-T1]` | — |
| D1 | EP-D-V2, BV-D4, BV-D5, DT R1, R2 (DR1) | `test_discount_decision_table[R1, R2]`, `test_discount_boundaries[BV-D4, BV-D5]`, `test_order_total[BV-T3, BV-T4, BV-T6]` | DEF-01 |
| D2 | EP-D-V1, BV-D2, BV-D3, DT R5, R6 (DR2) | `test_discount_decision_table[R5, R6]`, `test_discount_boundaries[BV-D2, BV-D3]`, `test_order_total[BV-T2]`, `test_successful_order_stores_total[premium]` | — |
| D3 | EP-D-V3, BV-D6, DT R3, R7 (DR3) | `test_discount_decision_table[R3, R7]`, `test_discount_boundaries[BV-D6]`, `test_order_total[BV-T5, BV-T7]`, `test_successful_order_stores_total[coupon-express]` | — |
| D4 | EP-D-V4, BV-D7, DT R4, R8 (DR4) | `test_discount_decision_table[R4, R8]`, `test_discount_boundaries[BV-D7]`, `test_order_total[BV-T1]`, `test_successful_order_stores_total[standard]` | — |
| D5 | EP-D-V5, DT R1 vs R2, R5 vs R6 | `test_discount_decision_table[R1, R5]` (premium + coupon), compared with `[R2, R6]` | — |
| S1 | EP-S-V1, BV-S4, BV-S5, BV-T9, DT R1–R4 (SR1) | `test_shipping_decision_table[R1, R2, R3, R4]`, `test_shipping_boundaries[BV-S4, BV-S5]`, `test_order_total[BV-T6, BV-T7, BV-T9]` | — |
| S2 | EP-S-V2, BV-S6, DT R5, R6 (SR2) | `test_shipping_decision_table[R5, R6]`, `test_shipping_boundaries[BV-S6]`, `test_order_total[BV-T2, BV-T3, BV-T4]`, `test_successful_order_stores_total[premium]` | — |
| S3 | EP-S-V3, BV-S7, BV-T8, DT R7 (SR3) | `test_shipping_decision_table[R7]`, `test_shipping_boundaries[BV-S7]`, `test_order_total[BV-T8]`, `test_successful_order_stores_total[coupon-express]` | — |
| S4 | EP-S-V4, BV-S2, BV-S3, DT R8 (SR4) | `test_shipping_decision_table[R8]`, `test_shipping_boundaries[BV-S2, BV-S3]`, `test_order_total[BV-T1, BV-T5]`, `test_successful_order_stores_total[standard]`, `test_standard_shipping` *(starter)* | — |
| T1 | EP-R-V1, BV-T1 – BV-T9 | `test_order_total[*]`, `test_successful_order_stores_total[*]`, `test_minimum_unit_price_accepted` | — |
| T2 | EP-R-V2, BV-T2, BV-T4, BV-T5 | `test_order_total[BV-T2, BV-T4, BV-T5]` | — |
| T3 | BV-T6, BV-T7 | `test_order_total[BV-T6, BV-T7]` | — |
| O1 | EP-O-V1, EP-O-I1, ST-07, ST-10, ST-13 | `test_duplicate_order_id_rejected_without_side_effects`, `test_invalid_transition_from_existing_order[ST-07, ST-10, ST-13]` | — |
| O2 | EP-O-V2, EP-O-I2 | `test_unknown_sku_rejected_without_side_effects` (invalid); every successful `place` test (valid) | — |
| O3 | EP-O-V3, EP-O-I3, BV-Q1, BV-Q2, BV-Q3, ST-02 | `test_invalid_quantity_rejected_without_side_effects[BV-Q1, BV-Q2]`, `test_valid_quantity_places_order[BV-Q3]`, `test_st02_place_invalid_from_none` | — |
| O4 | EP-O-V4, EP-O-I5, BV-U1, BV-U2, BV-U3 | `test_invalid_unit_price_rejected_without_side_effects[BV-U1, BV-U2]`, `test_minimum_unit_price_accepted` | — |
| O5 | EP-O-V3, EP-O-I4, EP-O-V5, BV-Q4 – BV-Q7 | `test_valid_quantity_places_order[BV-Q4, BV-Q5]`, `test_invalid_quantity_rejected_without_side_effects[BV-Q6]`, `test_order_with_zero_stock_rejected` | DEF-02 |
| O6 | all invalid `place` partitions (EP-O-I1 – I5), ST-02, ST-07, ST-10, ST-13 | `test_invalid_quantity_rejected_without_side_effects[*]`, `test_order_with_zero_stock_rejected`, `test_invalid_unit_price_rejected_without_side_effects[*]`, `test_unknown_sku_rejected_without_side_effects`, `test_duplicate_order_id_rejected_without_side_effects`, `test_st02_place_invalid_from_none`, `test_invalid_transition_from_existing_order[ST-07, ST-10, ST-13]` | — |
| O7 | BV-Q3, BV-Q4, BV-Q5, BV-U3, ST-01 | `test_valid_quantity_places_order[*]`, `test_minimum_unit_price_accepted`, `test_successful_order_stores_total[*]`, `test_st01_place_valid_from_none`, `test_order_reduces_stock` *(starter)* | — |
| L1 | EP-L-V2, EP-L-I2, ST-05, ST-06, ST-09, ST-11 | `test_st05_ship_placed_order`, `test_st06_cancel_placed_order`, `test_invalid_transition_from_existing_order[ST-09, ST-11]` | DEF-03 |
| L2 | ST-05 | `test_st05_ship_placed_order` | — |
| L3 | ST-06, ST-12 | `test_st06_cancel_placed_order`, `test_invalid_transition_from_existing_order[ST-12]` | — |
| L4 | EP-L-I2, ST-08, ST-09, ST-11, ST-12 | `test_invalid_transition_from_existing_order[ST-08, ST-09, ST-11, ST-12]` | DEF-03 |
| L5 | EP-L-V1, EP-L-I1, ST-03, ST-04 | `test_unknown_order_id_raises_key_error[ST-03, ST-04]` | — |

### 6.2 Completeness check

- **Requirements → tests:** all 25 requirements (P1, D1–D5, S1–S4, T1–T3,
  O1–O7, L1–L5) are traced to at least one automated test. No requirement
  is untested.
- **Design items → tests:** every EP partition, every BVA value (BV-D1 and
  BV-S1 are implemented as the negative-subtotal tests, each with all four
  flag combinations), all 8 + 8 complete decision-table rules and all 13
  state-transition cases (ST-01 – ST-13) are implemented. EP-O-V5 and
  EP-L-V1 are exercised by the fixtures (`Bookstore({"A": 5})` and the
  placed order `O1`).
- **Tests → requirements:** every one of the 76 tests (46 in
  `test_pricing.py`, 28 in `test_orders.py`, 2 starter tests) traces back to
  at least one requirement; each expanded test names its requirement IDs in
  its docstring or parameter ID.
- **Status:** on the corrected code all 76 tests pass (74 at commit
  `f0531bc`; BV-T8 and BV-T9 were added after mutation round 2).
  The three defects (DEF-01, DEF-02, DEF-03) were found by tests derived
  from BVA (D1, O5) and from the state-transition table (L1, L4); see
  `docs/defect_reports.md`.
