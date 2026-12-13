import argparse
import csv
import datetime
import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TIMEOUT_SECONDS = 30

SUITES = {
    "starter": ["tests/test_starter.py"],
    "expanded": ["tests"],
}

MUTANTS = [
    ("M01", "bookstore/pricing.py", 2, "subtotal < 0", "subtotal <= 0", "relational"),
    ("M02", "bookstore/pricing.py", 4, "subtotal >= 10000", "subtotal > 10000", "relational"),
    ("M03", "bookstore/pricing.py", 4, "premium and", "premium or", "Boolean"),
    ("M04", "bookstore/pricing.py", 5, "return 15", "return 10", "constant"),
    ("M05", "bookstore/pricing.py", 8, "if coupon:", "if not coupon:", "Boolean"),
    ("M06", "bookstore/pricing.py", 16, "subtotal >= 15000", "subtotal > 15000", "relational"),
    ("M07", "bookstore/pricing.py", 16, ">= 15000", ">= 10000", "constant"),
    ("M08", "bookstore/pricing.py", 19, "return 500", "return 1500", "constant"),
    ("M09", "bookstore/pricing.py", 22, "return 1000", "return 1500", "constant"),
    ("M10", "bookstore/pricing.py", 26, "// 100", "/ 100", "arithmetic"),
    ("M11", "bookstore/pricing.py", 27, "subtotal - discount", "subtotal + discount", "arithmetic"),
    ("M12", "bookstore/orders.py", 10, "order_id in self.orders", "order_id not in self.orders", "Boolean"),
    ("M13", "bookstore/orders.py", 12, "or quantity <= 0", "and quantity <= 0", "Boolean"),
    ("M14", "bookstore/orders.py", 12, "quantity <= 0", "quantity < 0", "relational"),
    ("M15", "bookstore/orders.py", 12, "unit_price <= 0", "unit_price < 0", "relational"),
    ("M16", "bookstore/orders.py", 14, "quantity > self.stock[sku]", "quantity >= self.stock[sku]", "relational"),
    ("M17", "bookstore/orders.py", 17, "-= quantity", "+= quantity", "arithmetic"),
    ("M18", "bookstore/orders.py", 24, "!= 'PLACED'", "== 'PLACED'", "relational"),
    ("M19", "bookstore/orders.py", 30, "!= 'PLACED'", "== 'PLACED'", "relational"),
    ("M20", "bookstore/orders.py", 32, "+= order['quantity']", "-= order['quantity']", "arithmetic"),
]

ROUND2_MUTANTS = [
    ("M21", "bookstore/pricing.py", 8, "if coupon:", "if coupon or premium:", "Boolean"),
    ("M22", "bookstore/pricing.py", 20, "if express:", "if express or premium:", "Boolean"),
    ("M23", "bookstore/pricing.py", 27, "premium, express)", "premium, False)", "constant"),
    ("M24", "bookstore/pricing.py", 26, "premium, coupon)", "premium, False)", "constant"),
    ("M25", "bookstore/orders.py", 16, "quantity * unit_price", "quantity + unit_price", "arithmetic"),
    ("M26", "bookstore/orders.py", 26, "'SHIPPED'", "'CANCELLED'", "constant"),
]


def tree_hashes():
    hashes = {}
    for folder in ("bookstore", "tests"):
        for path in sorted((REPO / folder).glob("*.py")):
            hashes[str(path.relative_to(REPO))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def make_copy():
    workdir = Path(tempfile.mkdtemp(prefix="bookstore_mutant_"))
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache")
    for folder in ("bookstore", "tests"):
        shutil.copytree(REPO / folder, workdir / folder, ignore=ignore)
    return workdir


def apply_mutant(workdir, file, line_no, original, mutated):
    path = workdir / file
    lines = path.read_text().splitlines(keepends=True)
    line = lines[line_no - 1]
    count = line.count(original)
    if count != 1:
        raise SystemExit(
            f"{file}:{line_no}: expected '{original}' exactly once, found {count}: {line!r}"
        )
    lines[line_no - 1] = line.replace(original, mutated)
    path.write_text("".join(lines))
    return line.strip(), lines[line_no - 1].strip()


def run_env():
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def check_import_location(workdir):
    out = subprocess.run(
        [sys.executable, "-c", "import bookstore; print(bookstore.__file__)"],
        cwd=workdir, env=run_env(), capture_output=True, text=True,
    ).stdout.strip()
    if not Path(out).resolve().is_relative_to(workdir.resolve()):
        raise SystemExit(f"bookstore imported from {out}, not from the temporary copy")


def run_suite(workdir, suite):
    cmd = [sys.executable, "-m", "pytest", "-q", "-rf", "-p", "no:cacheprovider", *SUITES[suite]]
    try:
        proc = subprocess.run(cmd, cwd=workdir, env=run_env(), capture_output=True,
                              text=True, timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired as exc:
        raw = (exc.stdout or b"").decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        return "timeout", [], raw + f"\nTIMEOUT after {TIMEOUT_SECONDS} s\n"
    raw = proc.stdout + proc.stderr
    failing = [
        line[len("FAILED "):].split(" - ")[0].replace("tests/", "", 1)
        for line in proc.stdout.splitlines() if line.startswith("FAILED ")
    ]
    if proc.returncode == 0:
        outcome = "survived"
    elif proc.returncode == 1 and failing:
        outcome = "killed"
    else:
        outcome = "invalid"
    return outcome, failing, raw


def git_head():
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO,
                          capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "bookstore", "tests"], cwd=REPO,
                           capture_output=True, text=True).stdout.strip()
    return head, bool(dirty)


def score(results, suite):
    killed = sum(1 for r in results if r[suite] == "killed")
    survived = sum(1 for r in results if r[suite] == "survived")
    invalid = sum(1 for r in results if r[suite] == "invalid")
    timeout = sum(1 for r in results if r[suite] == "timeout")
    pct = 100 * killed / (killed + survived) if killed + survived else 0.0
    return killed, survived, invalid, timeout, pct


def main():
    parser = argparse.ArgumentParser(description="Controlled mutation experiment")
    parser.add_argument("--round", type=int, default=1)
    args = parser.parse_args()

    out_dir = REPO / "evidence" / "04_mutation" / f"round{args.round}"
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    before = tree_hashes()
    head, dirty = git_head()
    import pytest
    header = [
        f"Date: {datetime.datetime.now().isoformat(timespec='seconds')}",
        f"Commit: {head}{' (bookstore/ or tests/ has uncommitted changes)' if dirty else ''}",
        f"Python {platform.python_version()}, pytest {pytest.__version__}",
        f"Starter suite: {' '.join(SUITES['starter'])}; expanded suite: {' '.join(SUITES['expanded'])}",
        f"Timeout per suite run: {TIMEOUT_SECONDS} s",
    ]
    for line in header:
        print(line)
    workdir = make_copy()
    try:
        check_import_location(workdir)
        for suite in SUITES:
            outcome, failing, raw = run_suite(workdir, suite)
            (raw_dir / f"baseline_{suite}.txt").write_text(raw)
            summary = raw.strip().splitlines()[-1] if raw.strip() else ""
            print(f"Baseline {suite:8}: {summary}")
            if outcome != "survived":
                raise SystemExit(f"Baseline {suite} suite does not pass; aborting.")
    finally:
        shutil.rmtree(workdir)

    results = []
    mutants = MUTANTS + (ROUND2_MUTANTS if args.round >= 2 else [])
    for mid, file, line_no, original, mutated, operator in mutants:
        workdir = make_copy()
        try:
            orig_line, mut_line = apply_mutant(workdir, file, line_no, original, mutated)
            row = {"id": mid, "location": f"{file}:{line_no}", "operator": operator,
                   "original": orig_line, "mutated": mut_line}
            for suite in SUITES:
                outcome, failing, raw = run_suite(workdir, suite)
                (raw_dir / f"{mid}_{suite}.txt").write_text(
                    f"{mid} {file}:{line_no}\n- {orig_line}\n+ {mut_line}\n\n{raw}")
                row[suite] = outcome
                row[f"{suite}_killers"] = failing
        finally:
            shutil.rmtree(workdir)
        results.append(row)
        print(f"{mid} {row['location']:24} starter={row['starter']:8} "
              f"expanded={row['expanded']:8} ({len(row['expanded_killers'])} failing)")

    after = tree_hashes()
    if before != after:
        raise SystemExit("Real working tree changed during the experiment!")
    print("Working tree unchanged (SHA-256 of bookstore/*.py and tests/*.py identical).")

    with open(out_dir / "results.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "location", "operator", "original", "mutated",
                         "starter", "expanded", "starter_killers", "expanded_killers"])
        for r in results:
            writer.writerow([r["id"], r["location"], r["operator"], r["original"], r["mutated"],
                             r["starter"], r["expanded"], "; ".join(r["starter_killers"]),
                             "; ".join(r["expanded_killers"])])

    md = [f"# Mutation experiment — round {args.round}", ""]
    md += [f"- {line}" for line in header]
    md += ["- Working tree unchanged after the run (SHA-256 check passed).", ""]
    md += ["| ID | File:line | Operator | Original | Mutated | Starter | Expanded | Killing tests (expanded) |",
           "|----|-----------|----------|----------|---------|---------|----------|--------------------------|"]
    for r in results:
        killers = ", ".join(f"`{k}`" for k in r["expanded_killers"]) or "—"
        md.append(f"| {r['id']} | `{r['location']}` | {r['operator']} | `{r['original']}` | "
                  f"`{r['mutated']}` | {r['starter']} | {r['expanded']} | {killers} |")
    md += ["", "Starter-suite killing tests:", ""]
    for r in results:
        if r["starter_killers"]:
            md.append(f"- {r['id']}: " + ", ".join(f"`{k}`" for k in r["starter_killers"]))
    md += ["", "## Provisional scores (before equivalence review)", "",
           "| Suite | Killed | Survived | Invalid | Timeout | Score |",
           "|-------|-------:|---------:|--------:|--------:|------:|"]
    for suite in SUITES:
        k, s, i, t, pct = score(results, suite)
        md.append(f"| {suite} | {k} | {s} | {i} | {t} | {k}/({k}+{s}) = {pct:.1f} % |")
    md += ["", "Survived mutants are not assumed to be equivalent; each one is reviewed "
           "manually before the final score is calculated."]
    (out_dir / "results.md").write_text("\n".join(md) + "\n")

    print()
    for suite in SUITES:
        k, s, i, t, pct = score(results, suite)
        print(f"{suite:8}: killed {k}, survived {s}, invalid {i}, timeout {t}, score {pct:.1f} %")
    print(f"Results written to {out_dir.relative_to(REPO)}/")


if __name__ == "__main__":
    main()
