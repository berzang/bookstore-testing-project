import argparse
import datetime
import os
import platform
import random
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TESTS = {
    "test_place_order_returns_total": "place",
    "test_unknown_order_cancel_leaves_stock_unchanged": "cancel-unknown",
}


def run_once(target, order):
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cmd = [sys.executable, "-m", "pytest", "-q", "-rf", "-p", "no:cacheprovider",
           *[f"{target}::{name}" for name in order]]
    proc = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True)
    failed = [TESTS[line.split("::")[1].split(" ")[0]]
              for line in proc.stdout.splitlines() if line.startswith("FAILED ")]
    summary = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    return proc.returncode, failed, summary


def main():
    parser = argparse.ArgumentParser(description="Repeat the flaky-test demonstration")
    parser.add_argument("version", choices=["before", "after"])
    parser.add_argument("--runs", type=int, default=10)
    args = parser.parse_args()

    target = f"flaky_demo/demo_{args.version}.py"
    out_dir = REPO / "evidence" / "06_flaky"
    out_dir.mkdir(parents=True, exist_ok=True)

    lines = [
        f"Target: {target}",
        f"Date: {datetime.datetime.now().isoformat(timespec='seconds')}",
        f"Python {platform.python_version()}; test order shuffled randomly for every run",
        "",
    ]
    passes = 0
    for run in range(1, args.runs + 1):
        order = list(TESTS)
        random.shuffle(order)
        code, failed, summary = run_once(target, order)
        outcome = "PASS" if code == 0 else "FAIL"
        passes += code == 0
        lines.append(f"run {run:2}: {outcome}  order: {' -> '.join(TESTS[n] for n in order):26}"
                     f"  failed: {', '.join(failed) or '-'}  ({summary})")
    lines += ["", f"Result: {passes}/{args.runs} runs passed, {args.runs - passes} failed"]

    text = "\n".join(lines) + "\n"
    print(text, end="")
    (out_dir / f"{args.version}.txt").write_text(text)


if __name__ == "__main__":
    main()
