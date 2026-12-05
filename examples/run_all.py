"""Run every example script in this folder; any failure fails the run (the shared tests workflow calls it)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    """Run each example in a scratch directory, so the reports they write stay out of the checkout."""
    scripts = sorted(p for p in HERE.glob("*.py") if p.name != Path(__file__).name)
    failed = []
    for script in scripts:
        with tempfile.TemporaryDirectory() as scratch:
            env = dict(os.environ, MPLBACKEND="Agg")
            result = subprocess.run([sys.executable, str(script)], cwd=scratch, env=env)
        print(f"{'ok  ' if result.returncode == 0 else 'FAIL'} {script.name}")
        if result.returncode != 0:
            failed.append(script.name)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
