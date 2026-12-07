#!/usr/bin/env python3
"""Preflight a retained Project D source bundle before processing batches."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from openpyxl import load_workbook
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "artifacts" / "runs"
REQUIRED_SOURCES = {
    "travel-registers", "initial-claims", "claim-updates", "receipts", "policy"
}
REQUIRED_TABS = {
    "People", "Trips", "Merchant payments", "FX", "Caps", "Budget",
    "Review ledger", "Review packets", "Finance activity", "Travel cancellations",
}
SOURCE_FILES = {
    "travel-registers": "sources/travel-registers.xlsx",
    "initial-claims": "sources/initial-claims.pdf",
    "claim-updates": "sources/claim-updates.pdf",
    "receipts": "sources/receipts.pdf",
    "policy": "sources/policy-accessibility.txt",
}


class PreflightError(Exception):
    pass


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def validate(run_id: str) -> list[tuple[str, str, str]]:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", run_id):
        raise PreflightError("run-id must use lowercase letters, digits, and hyphens")
    run_dir = RUNS / run_id
    manifest_path = run_dir / "sources.json"
    if not manifest_path.is_file():
        raise PreflightError(f"Missing source manifest: {manifest_path.relative_to(ROOT)}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if manifest.get("run_id") != run_id:
        raise PreflightError("sources.json run_id does not match the run directory")
    if not manifest.get("source_version"):
        raise PreflightError("sources.json must record source_version")
    clock = manifest.get("case_clock") or {}
    try:
        date.fromisoformat(clock["date"])
        ZoneInfo(clock["timezone"])
    except (KeyError, TypeError, ValueError, ZoneInfoNotFoundError) as exc:
        raise PreflightError("case_clock must contain a valid ISO date and IANA timezone") from exc

    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise PreflightError("sources.json files must be an array")
    by_id: dict[str, dict] = {}
    metadata_fields = {"status", "error", "url", "version", "sha256", "locator", "observed_at", "path", "source_id"}
    for item in entries:
        if not isinstance(item, dict):
            raise PreflightError("Each source manifest entry must be an object")
        missing_fields = metadata_fields - set(item)
        if missing_fields:
            raise PreflightError(f"Source entry is missing fields: {', '.join(sorted(missing_fields))}")
        source_id = item["source_id"]
        if source_id in by_id:
            raise PreflightError(f"Duplicate source_id: {source_id}")
        by_id[source_id] = item
        if item["status"] != "read" or item["error"] not in (None, ""):
            raise PreflightError(f"Source {source_id} is not recorded as a successful read")
        if not all(str(item.get(key) or "").strip() for key in ("url", "version", "locator", "observed_at", "path", "sha256")):
            raise PreflightError(f"Source {source_id} has blank version, locator, time, path, URL, or hash")
        try:
            observed = datetime.fromisoformat(str(item["observed_at"]).replace("Z", "+00:00"))
        except ValueError as exc:
            raise PreflightError(f"Source {source_id} has an invalid observed_at timestamp") from exc
        if observed.tzinfo is None:
            raise PreflightError(f"Source {source_id} observed_at must include a timezone")
        rel = Path(item["path"])
        if rel.is_absolute() or ".." in rel.parts:
            raise PreflightError(f"Unsafe retained path for source {source_id}: {rel}")
        path = run_dir / rel
        if not path.is_file():
            raise PreflightError(f"Retained file missing for source {source_id}: {rel}")
        if digest(path).lower() != str(item["sha256"]).lower():
            raise PreflightError(f"SHA-256 mismatch for source {source_id}: {rel}")

    missing = REQUIRED_SOURCES - set(by_id)
    extra = set(by_id) - REQUIRED_SOURCES
    if missing or extra:
        details = []
        if missing:
            details.append("missing " + ", ".join(sorted(missing)))
        if extra:
            details.append("unexpected " + ", ".join(sorted(extra)))
        raise PreflightError("Source manifest mismatch: " + "; ".join(details))

    summaries = []
    for source_id, expected_path in SOURCE_FILES.items():
        item = by_id[source_id]
        if Path(item["path"]).as_posix() != expected_path:
            raise PreflightError(f"Source {source_id} should be retained at {expected_path}")
        path = run_dir / expected_path
        if source_id == "travel-registers":
            workbook = load_workbook(path, read_only=True, data_only=True)
            try:
                tabs = set(workbook.sheetnames)
                missing_tabs = REQUIRED_TABS - tabs
                if missing_tabs:
                    raise PreflightError("Travel Registers is missing tabs: " + ", ".join(sorted(missing_tabs)))
                locator = str(item["locator"]).casefold()
                unlisted = [tab for tab in REQUIRED_TABS if tab.casefold() not in locator]
                if unlisted:
                    raise PreflightError("Travel Registers locator does not identify tabs: " + ", ".join(sorted(unlisted)))
                for sheet in workbook.worksheets:
                    row = next(sheet.iter_rows(min_row=5, max_row=5, values_only=True), None)
                    if not row or not any(value is not None for value in row):
                        raise PreflightError(f"Travel Registers tab {sheet.title} has no header row at row 5")
                summaries.append((source_id, f"{len(workbook.sheetnames)} workbook tabs", item["sha256"][:12]))
            finally:
                workbook.close()
        elif path.suffix.lower() == ".pdf":
            reader = PdfReader(str(path))
            page_match = re.search(r"pages\s+1\s*[-–]\s*(\d+)", str(item["locator"]), re.IGNORECASE)
            if not page_match:
                raise PreflightError(f"Source {source_id} locator must state complete page coverage (1-N)")
            expected_pages = int(page_match.group(1))
            if len(reader.pages) != expected_pages:
                raise PreflightError(f"Source {source_id} locator says {expected_pages} pages; file has {len(reader.pages)}")
            empty_pages = [i for i, page in enumerate(reader.pages, start=1) if not (page.extract_text() or "").strip()]
            if empty_pages:
                raise PreflightError(f"Source {source_id} has pages without extractable text: {empty_pages[:10]}")
            summaries.append((source_id, f"{len(reader.pages)} searchable PDF pages", item["sha256"][:12]))
        else:
            content = path.read_text(encoding="utf-8-sig").strip()
            if not content:
                raise PreflightError(f"Source {source_id} is empty")
            summaries.append((source_id, f"{len(content)} text characters", item["sha256"][:12]))
    return summaries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    try:
        summaries = validate(args.run_id)
    except (PreflightError, OSError, ValueError, KeyError) as exc:
        print(f"Preflight failed: {exc}", file=sys.stderr)
        return 2
    print(f"Source bundle preflight passed for run {args.run_id}.")
    for source_id, scope, sha in summaries:
        print(f"  {source_id}: {scope}; SHA-256 {sha[:12]}")
    print("This checks retained-file integrity and declared scope; it cannot prove the live sources were freshly read.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
