#!/usr/bin/env python3
"""Preflight a run, process missing batches in order, and verify the result."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

try:
    from .prepare_run import PreflightError, validate as validate_source_bundle
except ImportError:
    from prepare_run import PreflightError, validate as validate_source_bundle


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "artifacts" / "runs"


def contiguous_prefix(batch_dir: Path) -> int:
    existing = {n for n in range(1, 5) if (batch_dir / f"{n}.json").is_file()}
    prefix = 0
    while prefix + 1 in existing:
        prefix += 1
    if existing != set(range(1, prefix + 1)):
        raise PreflightError(f"Sealed batches are not a contiguous prefix: {sorted(existing)}")
    return prefix


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--through-batch", type=int, default=4, choices=range(1, 5))
    args = parser.parse_args()
    try:
        summaries = validate_source_bundle(args.run_id)
        print(f"Preflight passed for {len(summaries)} retained sources.")
        batch_dir = RUNS / args.run_id / "batches"
        prefix = contiguous_prefix(batch_dir)
        if prefix > args.through_batch:
            raise PreflightError(f"Run already contains a batch after --through-batch {args.through_batch}")
        if prefix < args.through_batch:
            for batch in range(prefix + 1, args.through_batch + 1):
                result = subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "process_claims.py"), "--run-id", args.run_id, "--batch", str(batch)],
                    cwd=ROOT,
                    check=False,
                )
                if result.returncode:
                    print(f"Stopped at batch {batch} (exit {result.returncode}); earlier sealed batches were preserved.", file=sys.stderr)
                    return result.returncode
        else:
            print(f"Batches through {args.through_batch} are already sealed; leaving them unchanged.")
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "verify_run.py"), "--run-id", args.run_id, "--through-batch", str(args.through_batch)],
            cwd=ROOT,
            check=False,
        )
        return result.returncode
    except (PreflightError, OSError, ValueError) as exc:
        print(f"Batch run stopped before processing: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
