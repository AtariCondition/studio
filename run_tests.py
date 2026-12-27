#!/usr/bin/env python3
"""Run every Studio test suite from one command.

Usage: python3 run_tests.py [--fast]   (--fast skips the slow QM suite)
Exit 0 when everything passes.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

STUDIO = Path(__file__).resolve().parent
PY = sys.executable

SUITES = [
    ("scaffold", [PY, "-m", "unittest", "discover", "-s", "tests"], STUDIO),
    ("ark-validator", [PY, "examples/run_tests.py"], STUDIO / "ark"),
    ("ark-publisher", [PY, "examples/test_publish.py"], STUDIO / "ark"),
    ("quartermaster", [PY, "-m", "unittest", "discover", "-s", "tests"], STUDIO / "quartermaster"),
    ("truthbook", [PY, "-m", "unittest", "discover", "-s", "tests"], STUDIO / "truthbook"),
]


def main(argv: list[str]) -> int:
    fast = "--fast" in argv
    failed: list[str] = []
    for name, cmd, cwd in SUITES:
        if fast and name == "quartermaster":
            print(f"— {name}: skipped (--fast)")
            continue
        print(f"=== {name} ===", flush=True)
        r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode == 0:
            tail = [l for l in out.splitlines() if l.strip()][-2:]
            print("  OK " + (" · ".join(tail) if tail else ""))
        else:
            failed.append(name)
            print(f"  FAILED (exit {r.returncode})")
            print("\n".join(out.splitlines()[-40:]))
    print()
    if failed:
        print(f"FAILED suites: {', '.join(failed)}")
        return 1
    print("all suites passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
