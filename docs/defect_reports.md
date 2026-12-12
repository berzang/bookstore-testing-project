# Defect Reports

All defects were found by running the expanded test suite against the
original implementation (tag `baseline-original`, commit `c917f95`) with
Python 3.12.16 and pytest 8.4.2. Result: **6 failed, 68 passed**
(`evidence/02_original_failures/pytest_v.txt`). The six failing tests trace
back to three distinct defects.

| Defect | Requirement | Location | Failing tests |
|--------|-------------|----------|---------------|
| DEF-01 | D1 | `bookstore/pricing.py:4` | 4 |
| DEF-02 | O5 | `bookstore/orders.py:14` | 1 |
| DEF-03 | L1, L4 | `bookstore/orders.py:30` | 1 |

---

## DEF-01 — Premium customer with subtotal exactly 10,000 receives 10 % instead of 15 %

**Requirement:** D1 — "Premium customers receive 15% discount for subtotals
of at least 10,000 cents, otherwise 10%."

**Reproducing tests:**

- `tests/test_pricing.py::test_discount_decision_table[R1]`
- `tests/test_pricing.py::test_discount_decision_table[R2]`
- `tests/test_pricing.py::test_discount_boundaries[BV-D4]`
- `tests/test_pricing.py::test_order_total[BV-T3]`

**Expected vs. actual:**

| Call | Expected | Actual |
|------|---------:|-------:|
| `discount_rate(10000, True, True)` | 15 | 10 |
| `discount_rate(10000, True, False)` | 15 | 10 |
| `order_total(10000, True, False, False)` | 9,000 | 9,500 |

`discount_rate(10001, True, False)` (BV-D5) correctly returns 15, and
`discount_rate(9999, True, False)` (BV-D3) correctly returns 10. The fault
appears only on the boundary value itself.

**Cause:** the threshold comparison uses a strict inequality:

```python
if premium and subtotal > 10000:
```

"At least 10,000" means `>=`.

**Proposed correction:**

```python
if premium and subtotal >= 10000:
```

---

## DEF-02 — Ordering exactly the available stock is rejected

**Requirement:** O5 — "A new order requires … sufficient stock. Ordering
exactly the available stock is permitted."

**Reproducing test:**

- `tests/test_orders.py::test_valid_quantity_places_order[BV-Q5]`

**Expected vs. actual** (stock of `A` = 5):

| Call | Expected | Actual |
|------|----------|--------|
| `place("O1", "A", 5, 1000)` | order placed, status `PLACED`, stock 0 | `ValueError: insufficient stock` (raised at `orders.py:15`) |

Quantities 4 (BV-Q4) and 6 (BV-Q6) behave correctly; only the boundary
value 5 fails.

**Cause:** the stock check rejects a quantity equal to the stock:

```python
if quantity >= self.stock[sku]:
    raise ValueError('insufficient stock')
```

Stock is insufficient only when the quantity is greater than the stock.

**Proposed correction:**

```python
if quantity > self.stock[sku]:
    raise ValueError('insufficient stock')
```

---

## DEF-03 — A shipped order can be cancelled

**Requirements:** L1 — "Only PLACED orders can be shipped or cancelled."
L4 — "SHIPPED and CANCELLED are terminal states. Invalid transitions raise
ValueError and must not change state or inventory."

**Reproducing test:**

- `tests/test_orders.py::test_invalid_transition_from_existing_order[ST-09]`

**Expected vs. actual** (order `O1` = 2 × `A`, stock 5 → 3, then shipped):

| Call | Expected | Actual |
|------|----------|--------|
| `cancel("O1")` on a `SHIPPED` order | `ValueError`; status stays `SHIPPED`; stock stays 3 | no exception (`Failed: DID NOT RAISE <class 'ValueError'>`) |

State observed with a reproduction script
(`evidence/02_original_failures/def03_reproduction.txt`):

```
after place : PLACED stock = 3
after ship  : SHIPPED stock = 3
after cancel: CANCELLED stock = 5
```

The shipped order is moved to `CANCELLED` and its 2 units are added back to
inventory, although they have already been shipped. Both the state and the
inventory change, violating L4.

The related transition CANCELLED → cancel (ST-12) is correctly rejected;
only the SHIPPED case is missing.

**Cause:** `cancel` only rejects orders that are already cancelled:

```python
if order['status'] == 'CANCELLED':
    raise ValueError('invalid transition')
```

A `SHIPPED` order passes this check, so its status is overwritten and its
stock is added back to inventory.

**Proposed correction** (same guard as `ship`):

```python
if order['status'] != 'PLACED':
    raise ValueError('invalid transition')
```

---

## Correction procedure

Each defect is corrected in its own Git commit. After each commit the full
suite is run; the failing tests listed for that defect must pass, and no
previously passing test may fail. Test assertions are not modified.

## Verification

| Step | Commit | Change | Result of full suite | Evidence |
|------|--------|--------|----------------------|----------|
| Original code | `c917f95` | — | 6 failed, 68 passed | `evidence/02_original_failures/pytest_v.txt` |
| Fix DEF-01 | `6fd0a46` | `pricing.py:4` `>` → `>=` | 2 failed, 72 passed | `evidence/03_fixes/after_def01.txt` |
| Fix DEF-02 | `85fca0c` | `orders.py:14` `>=` → `>` | 1 failed, 73 passed | `evidence/03_fixes/after_def02.txt` |
| Fix DEF-03 | `f0531bc` | `orders.py:30` `== 'CANCELLED'` → `!= 'PLACED'` | 74 passed | `evidence/03_fixes/after_def03.txt` |

Each fix made exactly the failing tests listed for its defect pass; no
previously passing test failed (no regressions).

DEF-03 reproduction before and after the fix (same script):

```
original code                      corrected code
after ship  : SHIPPED stock = 3    after ship  : SHIPPED stock = 3
                                   cancel raised ValueError: invalid transition
after cancel: CANCELLED stock = 5  after cancel: SHIPPED stock = 3
```

Evidence: `evidence/02_original_failures/def03_reproduction.txt`,
`evidence/03_fixes/def03_after_fix.txt`.
