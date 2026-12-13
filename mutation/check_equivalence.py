import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_mutants import MUTANTS, REPO, ROUND2_MUTANTS

CANDIDATES = ["M21", "M22"]
CONTROLS = ["M02", "M06"]
SUBTOTALS = range(-1, 30001)
FLAGS = list(itertools.product([False, True], repeat=3))
FUNCTIONS = ["discount_rate", "shipping_fee", "order_total"]


def load(source):
    namespace = {}
    exec(compile(source, "pricing.py", "exec"), namespace)
    return namespace


def mutate(source, line_no, original, mutated):
    lines = source.splitlines(keepends=True)
    assert lines[line_no - 1].count(original) == 1
    lines[line_no - 1] = lines[line_no - 1].replace(original, mutated)
    return "".join(lines)


def call(func, args):
    try:
        return ("value", func(*args))
    except Exception as exc:
        return ("raises", type(exc).__name__)


def arguments(name, subtotal, premium, coupon, express):
    if name == "discount_rate":
        return (subtotal, premium, coupon)
    if name == "shipping_fee":
        return (subtotal, premium, express)
    return (subtotal, premium, coupon, express)


def compare(original, mutant):
    checked = 0
    differences = []
    for name in FUNCTIONS:
        for subtotal in SUBTOTALS:
            for premium, coupon, express in FLAGS:
                args = arguments(name, subtotal, premium, coupon, express)
                checked += 1
                expected = call(original[name], args)
                actual = call(mutant[name], args)
                if expected != actual:
                    differences.append((name, args, expected, actual))
    return checked, differences


def main():
    source = (REPO / "bookstore" / "pricing.py").read_text()
    original = load(source)
    table = {m[0]: m for m in MUTANTS + ROUND2_MUTANTS}
    print(f"Domain: subtotal {SUBTOTALS.start}..{SUBTOTALS.stop - 1}, "
          f"all 8 combinations of premium/coupon/express, functions {', '.join(FUNCTIONS)}")
    for mid in CANDIDATES + CONTROLS:
        _, file, line_no, orig, mut, _ = table[mid]
        mutant = load(mutate(source, line_no, orig, mut))
        checked, differences = compare(original, mutant)
        role = "candidate" if mid in CANDIDATES else "control"
        print(f"{mid} ({role}) {file}:{line_no} '{orig}' -> '{mut}': "
              f"{checked} calls compared, {len(differences)} differences")
        for name, args, expected, actual in differences[:3]:
            print(f"    e.g. {name}{args}: original {expected[1]}, mutant {actual[1]}")


if __name__ == "__main__":
    main()
