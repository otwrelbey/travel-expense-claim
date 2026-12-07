#!/usr/bin/env python3
"""Verify retained source hashes, batch chain, schema, and key Project D outcomes."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    run_dir = ROOT / "artifacts" / "runs" / args.run_id
    manifest_path = run_dir / "sources.json"
    manifest = load_json(manifest_path)
    assert manifest["run_id"] == args.run_id
    for source in manifest["files"]:
        path = run_dir / source["path"]
        assert source["status"] == "read" and path.is_file(), source["source_id"]
        assert sha256(path) == source["sha256"], source["source_id"]

    schema = load_json(ROOT / "snapshot.schema.json")
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    snapshots = []
    for batch in range(1, 5):
        path = run_dir / "batches" / f"{batch}.json"
        snapshot = load_json(path)
        validator.validate(snapshot)
        assert snapshot["batch_id"] == str(batch)
        assert snapshot["source_binding"]["sha256"] == sha256(manifest_path)
        if batch > 1:
            previous_path = run_dir / "batches" / f"{batch-1}.json"
            assert snapshot["predecessor"]["sha256"] == sha256(previous_path)
        assert len(snapshot["admitted_event_ids"]) == len(set(snapshot["admitted_event_ids"]))
        snapshots.append(snapshot)

    final = snapshots[-1]
    claims = {claim["claim_id"]: claim for claim in final["claims"]}
    assert len(claims) == 121
    assert (claims["C19"]["revision"], claims["C19"]["status"], claims["C19"]["balance_cents"]) == (3, "closed-reimbursed", 0)
    assert claims["C18"]["status"] == "held"
    assert claims["C24"]["paid_cents"] == 5000
    assert claims["C121"]["paid_cents"] == 2000
    cancellations = {item["cancellation_id"]: item for item in final["travel_cancellations"]}
    assert cancellations["TC122"]["affected_claim_ids"] == []
    assert cancellations["TC019"]["financial_status"] == "resolved"
    assert cancellations["TC018"]["financial_status"] == "unresolved"
    print(f"Verified {len(manifest['files'])} source hashes, four schema-valid chained batches, and key outcomes for {len(claims)} claims.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
