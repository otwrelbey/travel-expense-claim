#!/usr/bin/env python3
"""Verify retained inputs, schema-valid batch history, and current handoff files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

try:
    from .prepare_run import PreflightError, validate as validate_source_bundle
except ImportError:
    from prepare_run import PreflightError, validate as validate_source_bundle


ROOT = Path(__file__).resolve().parents[1]


class VerificationError(Exception):
    pass


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(run_id: str, through_batch: int | None) -> tuple[int, int]:
    run_dir = ROOT / "artifacts" / "runs" / run_id
    validate_source_bundle(run_id)
    batch_dir = run_dir / "batches"
    existing = sorted(int(path.stem) for path in batch_dir.glob("[1-4].json"))
    if not existing:
        raise VerificationError("No batch snapshots found")
    batch = through_batch or max(existing)
    if existing != list(range(1, max(existing) + 1)):
        raise VerificationError(f"Batch snapshots are not a contiguous prefix: {existing}")
    if batch != max(existing):
        raise VerificationError(f"Requested batch {batch} is not the latest sealed batch ({max(existing)})")
    if batch not in range(1, 5):
        raise VerificationError("through-batch must be 1, 2, 3, or 4")

    schema = load_json(ROOT / "snapshot.schema.json")
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    manifest_hash = sha256(run_dir / "sources.json")
    latest = None
    for number in range(1, batch + 1):
        path = batch_dir / f"{number}.json"
        if not path.is_file():
            raise VerificationError(f"Missing batch snapshot {number}.json")
        snapshot = load_json(path)
        errors = sorted(validator.iter_errors(snapshot), key=lambda error: list(error.absolute_path))
        if errors:
            first = errors[0]
            pointer = "/" + "/".join(map(str, first.absolute_path))
            raise VerificationError(f"Batch {number} schema error at {pointer}: {first.message}")
        if snapshot["run_id"] != run_id or snapshot["batch_id"] != str(number):
            raise VerificationError(f"Batch {number} has mismatched run or batch identity")
        if snapshot["source_binding"]["sha256"] != manifest_hash:
            raise VerificationError(f"Batch {number} does not bind the current source manifest")
        if number > 1:
            predecessor = batch_dir / f"{number-1}.json"
            expected = {"path": f"batches/{number-1}.json", "sha256": sha256(predecessor)}
            if snapshot.get("predecessor") != expected:
                raise VerificationError(f"Batch {number} predecessor path or hash does not match")
        event_ids = snapshot["admitted_event_ids"]
        if len(event_ids) != len(set(event_ids)):
            raise VerificationError(f"Batch {number} repeats a Finance event ID")
        claim_ids = [claim["claim_id"] for claim in snapshot["claims"]]
        if len(claim_ids) != len(set(claim_ids)):
            raise VerificationError(f"Batch {number} repeats a current claim ID")
        latest = snapshot

    if latest is None:
        raise VerificationError("No snapshots were validated")
    queue = load_json(run_dir / "repair-queue.json")
    if queue.get("run_id") != run_id or queue.get("batch_id") != str(batch):
        raise VerificationError("repair-queue.json does not match the latest batch")
    if queue.get("open_items") != latest["issues"]:
        raise VerificationError("repair-queue.json open items do not match the latest snapshot")
    with (run_dir / "claims.csv").open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    current_claims = {claim["claim_id"] for claim in latest["claims"]}
    if {row["claim_id"] for row in rows} != current_claims:
        raise VerificationError("claims.csv claim IDs do not match the latest snapshot")
    report = (run_dir / "report.md").read_text(encoding="utf-8-sig")
    if f"- Run: {run_id}" not in report or f"- Arrival batch: {batch}" not in report:
        raise VerificationError("report.md does not identify the latest run and batch")
    return batch, len(current_claims)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--through-batch", type=int)
    args = parser.parse_args()
    try:
        batch, claim_count = verify(args.run_id, args.through_batch)
    except (PreflightError, VerificationError, OSError, ValueError, KeyError) as exc:
        print(f"Verification failed: {exc}", file=sys.stderr)
        return 2
    print(f"Verified {args.run_id} through batch {batch}: source bundle, schema and predecessor chain, repair queue, report, and {claim_count} claim rows.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
