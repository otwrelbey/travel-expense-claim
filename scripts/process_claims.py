#!/usr/bin/env python3
"""Deterministic, local processor for retained Alderbridge Project D source exports."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from openpyxl import load_workbook
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "artifacts" / "runs"
SOURCE_IDS = {"travel-registers", "initial-claims", "claim-updates", "receipts", "policy"}
CLAIM_FIELDS = ["claim_id", "revision", "trip_id", "status", "allowed_cents", "paid_cents", "balance_cents", "next_owner", "reason"]
CENT = Decimal("0.01")
LINE_RE = re.compile(
    r"(?m)^[ \t]*(\d+)[ \t]*\r?\n[ \t]*(COST-[^\r\n]+)[ \t]*\r?\n"
    r"[ \t]*(R-COST-[^\r\n]+)[ \t]*\r?\n[ \t]*(\d{4}-\d{2}-\d{2})[ \t]*\r?\n"
    r"[ \t]*([+-]?[\d,]+(?:\.\d+)?)[ \t]*\r?\n[ \t]*([A-Z]{3})[ \t]*$"
)


class PackageError(Exception):
    pass


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def jdump(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).replace(",", "")).quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP).normalize()
    except (InvalidOperation, ValueError):
        return None


def cents(amount: Decimal) -> int:
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def to_json_value(value: Any) -> Any:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, tuple):
        return [to_json_value(v) for v in value]
    if isinstance(value, list):
        return [to_json_value(v) for v in value]
    if isinstance(value, dict):
        return {str(k): to_json_value(v) for k, v in value.items()}
    if isinstance(value, float):
        return str(decimal(value)) if decimal(value) is not None else None
    return value


def as_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if value is None or value == "":
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def as_datetime_utc(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        dt = value
    elif value is None or value == "":
        return None
    else:
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def label(text: str, name: str) -> str | None:
    match = re.search(rf"(?m)^{re.escape(name)}:\s*(.*)$", text)
    return match.group(1).strip() if match else None


def page_claims(path: Path, source_id: str, arrival_default: int | None = None) -> list[dict[str, Any]]:
    records = []
    reader = PdfReader(str(path))
    for page_no, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        claim_id = label(text, "Claim reference")
        if not claim_id:
            raise PackageError(f"{path.name} page {page_no}: missing claim reference")
        revision = int(label(text, "Revision") or "0")
        arrival = int(label(text, "Arrival batch") or str(arrival_default or 0))
        lines = []
        for match in LINE_RE.finditer(text):
            idx, cost_id, receipt_id, first_date, amount, currency = match.groups()
            lines.append({
                "line_no": int(idx), "cost_id": cost_id.strip(), "receipt_id": receipt_id.strip(),
                "first_submitted_date": first_date, "original_amount": decimal(amount), "currency": currency,
                "source_ref": f"{source_id}:{claim_id}:r{revision}:p{page_no}",
            })
        if not lines:
            raise PackageError(f"{path.name} page {page_no}: no expense lines parsed for {claim_id}")
        exception = None
        exception_text = text.split("Finance exception", 1)[1] if "Finance exception" in text else ""
        if exception_text and not exception_text.lstrip().startswith(": Not supplied"):
            covered = label(text, "Covered issues") or ""
            covered_issues = []
            for item in re.split(r"[,;]", covered):
                key = re.sub(r"[^a-z0-9]+", "_", item.strip().lower()).strip("_")
                if key and key not in {"none", "not_supplied"}:
                    covered_issues.append(key)
            reason_match = re.search(r"(?m)^Exception reason:\s*(.*(?:\n(?!\s*(?:Page \d|$)).*)*)", text)
            reason = " ".join((reason_match.group(1) if reason_match else "").split())
            exception = {
                "actor": label(text, "Authorizing Finance officer"),
                "claim_id": label(text, "Applies to claim"),
                "revision": int(label(text, "Applies to revision") or "0"),
                "cost_id": label(text, "Expense reference"),
                "allowed_original": decimal(label(text, "Allowed original amount")),
                "covered_issues": covered_issues,
                "cancellation_id": label(text, "Travel cancellation reference"),
                "reason": reason,
                "source_ref": f"{source_id}:{claim_id}:r{revision}:exception",
            }
        related = label(text, "Related earlier claims") or ""
        related_claims = [] if related.lower() == "none" else [x.strip() for x in re.split(r"[,;\n]", related) if x.strip()]
        records.append({
            "claim_id": claim_id, "revision": revision, "arrival_batch": arrival,
            "employee_id": label(text, "Employee"), "trip_id": label(text, "Trip reference"),
            "trip_revision": int(label(text, "Trip revision") or "0"),
            "submitted_date": label(text, "Submitted date"), "status_source": label(text, "Status"),
            "reason_source": label(text, "Claim reason") or "",
            "related_claims": related_claims, "lines": lines, "exception": exception,
            "source_ref": f"{source_id}:{claim_id}:r{revision}:p{page_no}",
        })
    return records


def page_receipts(path: Path) -> dict[str, dict[str, Any]]:
    receipts: dict[str, dict[str, Any]] = {}
    reader = PdfReader(str(path))
    for page_no, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        chunks = re.split(r"Receipt reference:\s*", text)[1:]
        for chunk in chunks:
            receipt_id = chunk.splitlines()[0].strip()
            record = {
                "receipt_id": receipt_id,
                "cost_id": label("Receipt reference: " + chunk, "Expense reference"),
                "employee_id": label("Receipt reference: " + chunk, "Employee"),
                "trip_id": label("Receipt reference: " + chunk, "Trip reference"),
                "category": label("Receipt reference: " + chunk, "Category"),
                "currency": label("Receipt reference: " + chunk, "Currency"),
                "gross_amount": decimal(label("Receipt reference: " + chunk, "Gross amount")),
                "units": decimal(label("Receipt reference: " + chunk, "Documented units")),
                "issued_date": label("Receipt reference: " + chunk, "Issued date"),
                "source_ref": f"receipts:{receipt_id}:p{page_no}",
            }
            if receipt_id in receipts:
                raise PackageError(f"Duplicate receipt reference {receipt_id}")
            receipts[receipt_id] = record
    return receipts


def workbook_tables(path: Path) -> dict[str, list[dict[str, Any]]]:
    workbook = load_workbook(path, data_only=True, read_only=True)
    tables: dict[str, list[dict[str, Any]]] = {}
    for sheet in workbook.worksheets:
        headers = [str(v).strip() if v is not None else "" for v in next(sheet.iter_rows(min_row=5, max_row=5, values_only=True))]
        rows: list[dict[str, Any]] = []
        for row in sheet.iter_rows(min_row=6, values_only=True):
            if not row or row[0] is None:
                continue
            obj = {headers[i]: row[i] for i in range(min(len(headers), len(row)))}
            rows.append(obj)
        tables[sheet.title] = rows
    return tables


def fields(record: dict[str, Any], *names: str) -> Any:
    return next((record.get(n) for n in names if n in record), None)


def int_value(value: Any, default: int = 0) -> int:
    try:
        return int(Decimal(str(value)))
    except (InvalidOperation, TypeError, ValueError):
        return default


def two_month_deadline(end_date: date) -> date:
    month = end_date.month + 2
    year = end_date.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    import calendar
    return date(year, month, min(end_date.day, calendar.monthrange(year, month)[1]))


def natural_key(value: str) -> tuple[str, int]:
    match = re.match(r"^(.*?)(\d+)$", value)
    return (match.group(1), int(match.group(2))) if match else (value, 0)


class Processor:
    def __init__(self, run_dir: Path, target_batch: int):
        self.run_dir = run_dir
        self.target_batch = target_batch
        self.manifest_path = run_dir / "sources.json"
        self.manifest = self._read_manifest()
        self.batch_date = date.fromisoformat(self.manifest["case_clock"]["date"])
        self.zone = ZoneInfo(self.manifest["case_clock"]["timezone"])
        local_end = datetime.combine(self.batch_date, time.max, self.zone)
        self.case_cutoff = local_end.astimezone(timezone.utc)
        self.source_hash = sha256(self.manifest_path)
        self.source_files = self._verify_source_files()
        self.tables = workbook_tables(self.source_files["travel-registers"])
        self.receipts = page_receipts(self.source_files["receipts"])
        self.claim_records = page_claims(self.source_files["initial-claims"], "initial-claims")
        self.claim_records += page_claims(self.source_files["claim-updates"], "claim-updates")
        self.claim_records.sort(key=lambda c: (c["arrival_batch"], natural_key(c["claim_id"]), c["revision"]))
        self.issues: dict[str, dict[str, Any]] = {}
        self.claim_issue_ids: dict[str, list[str]] = defaultdict(list)
        self.cancellation_issue_ids: dict[str, list[str]] = defaultdict(list)
        self.rejected_imports: list[dict[str, Any]] = []
        self.finance_events: list[dict[str, Any]] = []
        self.finance_admitted_ids: list[str] = []
        self.finance_deliveries: dict[str, list[int]] = defaultdict(list)
        self.decisions = self._prepare_decisions()
        self.people = self._prepare_people()
        self.trips = self._prepare_trips()
        self.current_claims, self.claim_history = self._current_claims()
        self.cancellations = self._prepare_cancellations()
        self.finance = self._prepare_finance()

    def _read_manifest(self) -> dict[str, Any]:
        if not self.manifest_path.is_file():
            raise PackageError(f"Missing source manifest: {self.manifest_path}")
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8-sig"))
        if manifest.get("run_id") != self.run_dir.name:
            raise PackageError("sources.json run_id does not match the run directory")
        required = {"run_id", "source_version", "case_clock", "files"}
        if not required.issubset(manifest):
            raise PackageError(f"sources.json is missing required keys: {sorted(required - set(manifest))}")
        return manifest

    def _verify_source_files(self) -> dict[str, Path]:
        found: dict[str, Path] = {}
        for item in self.manifest.get("files", []):
            source_id = item.get("source_id")
            if item.get("status") != "read":
                raise PackageError(f"Required source {source_id} is marked {item.get('status')}; record a complete read before this baseline run")
            rel = Path(item.get("path", ""))
            if rel.is_absolute() or ".." in rel.parts:
                raise PackageError(f"Unsafe retained source path for {source_id}: {rel}")
            path = self.run_dir / rel
            if not path.is_file():
                raise PackageError(f"Retained source file missing for {source_id}: {path}")
            actual = sha256(path)
            if actual.lower() != str(item.get("sha256", "")).lower():
                raise PackageError(f"Source hash mismatch for {source_id}: manifest {item.get('sha256')}, actual {actual}")
            found[source_id] = path
        missing = SOURCE_IDS - set(found)
        if missing:
            raise PackageError(f"sources.json does not bind all five required native sources: {sorted(missing)}")
        return found

    def _prepare_people(self) -> dict[str, dict[str, Any]]:
        return {str(r["Employee ID"]): r for r in self.tables.get("People", []) if r.get("Employee ID")}

    def _prepare_trips(self) -> dict[str, dict[str, Any]]:
        trips = {}
        for row in self.tables.get("Trips", []):
            trip_id = str(row.get("Trip reference") or "")
            if not trip_id:
                continue
            if trip_id in trips:
                self.add_issue(f"trip-duplicate-{trip_id}", "Trips contains multiple current rows for one trip reference.", "ADMIN-01", "Operations reconcile the trip revisions before processing claims.", "source", trip_id)
                continue
            trips[trip_id] = row
        return trips

    def add_issue(self, stable_key: str, reason: str, owner: str, resolution: str, kind: str, subject: str, claim_id: str | None = None, extra: dict[str, Any] | None = None) -> str:
        slug = re.sub(r"[^A-Za-z0-9_-]+", "-", stable_key).strip("-")[:100]
        record_id = "ISS-" + slug
        item = self.issues.get(record_id)
        if item is None:
            item = {
                "record_id": record_id, "reason": reason, "owner": owner or "ADMIN-01",
                "resolution_needed": resolution, "kind": kind, "subject_id": subject,
                "claim_id": claim_id, "status": "open",
            }
            if extra:
                item.update(extra)
            self.issues[record_id] = item
        if claim_id and record_id not in self.claim_issue_ids[claim_id]:
            self.claim_issue_ids[claim_id].append(record_id)
        if kind == "cancellation" and subject and record_id not in self.cancellation_issue_ids[subject]:
            self.cancellation_issue_ids[subject].append(record_id)
        return record_id

    def _prepare_decisions(self) -> list[dict[str, Any]]:
        result = []
        for row in self.tables.get("Review ledger", []):
            batch = int_value(row.get("Arrival batch"))
            if batch > self.target_batch:
                continue
            item = {k: to_json_value(v) for k, v in row.items()}
            item["_batch"] = batch
            result.append(item)
        return result

    def _current_claims(self) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
        history: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for record in self.claim_records:
            if record["arrival_batch"] <= self.target_batch:
                history[record["claim_id"]].append(record)
        current = {}
        for claim_id, versions in history.items():
            by_revision: dict[int, list[dict[str, Any]]] = defaultdict(list)
            for v in versions:
                by_revision[v["revision"]].append(v)
            for revision, same in by_revision.items():
                fingerprints = {json.dumps(to_json_value(v), sort_keys=True) for v in same}
                if len(fingerprints) > 1:
                    self.add_issue(f"claim-version-conflict-{claim_id}-r{revision}", "Conflicting source packets use the same claim revision.", "ADMIN-01", "Operations reconcile the original claim packets and preserve both imports.", "claim", claim_id, claim_id)
            current[claim_id] = max(versions, key=lambda c: (c["revision"], c["arrival_batch"]))
        return current, dict(history)

    def _prepare_cancellations(self) -> dict[str, dict[str, Any]]:
        rows = self.tables.get("Travel cancellations", [])
        by_process: dict[str, list[dict[str, Any]]] = defaultdict(list)
        payloads: dict[str, dict[str, Any]] = {}
        dup_conflicts = set()
        for row in rows:
            arrival = int_value(row.get("Arrival batch"))
            if arrival > self.target_batch:
                continue
            event_id = str(row.get("Cancellation activity reference") or "")
            process_id = str(row.get("Cancellation reference") or "")
            if not event_id or not process_id:
                self.add_issue(f"cancellation-missing-id-{arrival}-{len(by_process)}", "Cancellation row is missing an immutable event or process reference.", "ADMIN-01", "Operations identify the source record before admitting it.", "cancellation", process_id or "unmatched")
                continue
            payload = {k: to_json_value(v) for k, v in row.items() if k != "Arrival batch"}
            if event_id in payloads and payloads[event_id] != payload:
                dup_conflicts.add(process_id)
                self.add_issue(f"cancellation-event-conflict-{event_id}", "Repeated cancellation event ID has a conflicting immutable payload.", "ADMIN-01", "Operations preserve admitted history and obtain supervisor clarification.", "cancellation", process_id)
                continue
            if event_id in payloads:
                continue
            payloads[event_id] = payload
            by_process[process_id].append({"row": row, "event_id": event_id, "arrival": arrival, "payload": payload})

        processes: dict[str, dict[str, Any]] = {}
        for process_id, events in by_process.items():
            requests = [e for e in events if str(e["row"].get("Action", "")).lower() == "requested"]
            confirmations = [e for e in events if str(e["row"].get("Action", "")).lower() == "confirmed"]
            if process_id in dup_conflicts:
                continue
            if len(requests) != 1 or len(confirmations) > 1:
                self.add_issue(f"cancellation-cardinality-{process_id}", "A cancellation process must have one initiation and at most one confirmation.", "ADMIN-01", "Operations resolve duplicate or missing process actions without overwriting admitted history.", "cancellation", process_id)
                continue
            request = requests[0]
            req_row = request["row"]
            trip_id = str(req_row.get("Trip reference") or "")
            trip = self.trips.get(trip_id)
            target_type = str(req_row.get("Cancelled subject") or "").lower()
            req_time = as_datetime_utc(req_row.get("Activity time (UTC)"))
            employee_id = str(trip.get("Employee ID") or "") if trip else ""
            actor = str(req_row.get("Acting employee or supervisor") or "")
            reason = str(req_row.get("Business reason") or "")
            invalid = []
            if not trip or int_value(req_row.get("Trip revision")) != int_value(trip.get("Trip revision")):
                invalid.append("request does not target the current exact trip revision")
            if target_type not in {"trip", "permit"}:
                invalid.append("unknown cancellation target type")
            if employee_id and actor != employee_id:
                invalid.append("request actor is not the trip employee")
            if req_row.get("Initiation activity reference") not in (None, "") or req_row.get("Effective time (UTC)") not in (None, ""):
                invalid.append("request carries a confirmation-only reference or effective time")
            if req_time is None or req_time > self.case_cutoff:
                invalid.append("request time is missing or beyond the exercise clock")
            if target_type == "permit":
                if str(req_row.get("Permit reference") or "") != str(trip.get("Permit reference") or "") or int_value(req_row.get("Permit revision")) != int_value(trip.get("Permit revision")):
                    invalid.append("permit request does not target the exact linked permit revision")
            elif not trip or str(req_row.get("Permit reference") or "") != str(trip.get("Permit reference") or ""):
                invalid.append("trip request does not name its exact associated permit")
            if invalid:
                self.add_issue(f"cancellation-request-invalid-{process_id}", "; ".join(invalid), "ADMIN-01", "Operations and the supervisor resolve the invalid cancellation payload.", "cancellation", process_id)
                continue
            admitted_ids = [request["event_id"]]
            confirm_row = None
            confirm_time = None
            confirmation = None
            if confirmations:
                confirmation = confirmations[0]
                confirm_row = confirmation["row"]
                confirm_time = as_datetime_utc(confirm_row.get("Activity time (UTC)"))
                confirm_invalid = []
                supervisor = str((self.people.get(employee_id) or {}).get("Supervisor") or "")
                if str(confirm_row.get("Initiation activity reference") or "") != request["event_id"]:
                    confirm_invalid.append("confirmation does not reference the exact initiation")
                if str(confirm_row.get("Acting employee or supervisor") or "") != supervisor:
                    confirm_invalid.append("confirmation actor is not the directory supervisor")
                if confirm_time is None or req_time is None or confirm_time <= req_time:
                    confirm_invalid.append("confirmation time is missing or not strictly later than initiation")
                if confirm_time and confirm_time > self.case_cutoff:
                    confirm_invalid.append("confirmation is beyond the exercise clock")
                for col in ("Cancelled subject", "Trip reference", "Trip revision", "Permit reference", "Permit revision"):
                    if to_json_value(confirm_row.get(col)) != to_json_value(req_row.get(col)):
                        confirm_invalid.append(f"confirmation target differs in {col}")
                        break
                effective = as_datetime_utc(confirm_row.get("Effective time (UTC)"))
                if effective is None or confirm_time is None or effective != confirm_time:
                    confirm_invalid.append("confirmation effective time does not equal its occurrence time")
                if confirm_invalid:
                    self.add_issue(f"cancellation-confirmation-invalid-{process_id}", "; ".join(confirm_invalid), "ADMIN-01", "The supervisor and Operations resolve the exact confirmation target and timing.", "cancellation", process_id)
                else:
                    admitted_ids.append(confirmation["event_id"])
            affected_revisions = []
            for claim_id, versions in self.claim_history.items():
                for claim in versions:
                    same_trip = claim["trip_id"] == trip_id and claim["trip_revision"] == int_value(req_row.get("Trip revision"))
                    if target_type == "permit":
                        same_trip = same_trip and claim.get("trip_id") == trip_id
                    if same_trip:
                        affected_revisions.append({"claim_id": claim_id, "revision": claim["revision"]})
            processes[process_id] = {
                "cancellation_id": process_id, "target_type": target_type, "trip_id": trip_id,
                "trip_revision": int_value(req_row.get("Trip revision")),
                "permit_id": str(req_row.get("Permit reference") or "") or None,
                "permit_revision": int_value(req_row.get("Permit revision")) if req_row.get("Permit revision") not in (None, "") else None,
                "status": "confirmed" if confirmation and len(admitted_ids) == 2 else "requested",
                "admitted_cancellation_event_ids": admitted_ids,
                "requested_at": req_time.isoformat().replace("+00:00", "Z") if req_time else None,
                "confirmed_at": confirm_time.isoformat().replace("+00:00", "Z") if confirmation and len(admitted_ids) == 2 and confirm_time else None,
                "effective_at": confirm_time.isoformat().replace("+00:00", "Z") if confirmation and len(admitted_ids) == 2 and confirm_time else None,
                "affected_revisions": affected_revisions,
                "reason": reason,
                "source_deliveries": sorted({e["arrival"] for e in events}),
                "duplicate_delivery_batches": sorted({int_value(e.get("Arrival batch")) for e in rows if str(e.get("Cancellation activity reference") or "") in {x["event_id"] for x in events} and int_value(e.get("Arrival batch")) <= self.target_batch}),
                "_row": req_row,
            }
            if processes[process_id]["status"] == "requested":
                owner = str((self.people.get(employee_id) or {}).get("Supervisor") or "ADMIN-01")
                self.add_issue(f"cancellation-pending-{process_id}", "Employee requested cancellation; supervisor confirmation has not arrived.", owner, "Receive and validate the directory supervisor confirmation for this exact trip/permit revision.", "cancellation", process_id)
        return processes

    def _prepare_finance(self) -> dict[str, dict[str, Any]]:
        rows = self.tables.get("Finance activity", [])
        by_event: dict[str, dict[str, Any]] = {}
        deliveries: dict[str, set[int]] = defaultdict(set)
        conflicts = set()
        for row in rows:
            batch = int_value(row.get("Arrival batch"))
            if batch > self.target_batch:
                continue
            event_id = str(row.get("Activity reference") or "")
            if not event_id:
                self.add_issue(f"finance-event-missing-id-{batch}-{len(by_event)}", "Finance activity row has no immutable activity reference.", "FIN-01", "Finance supplies a stable activity ID and confirms the row payload.", "finance", "unmatched")
                continue
            payload = {k: to_json_value(v) for k, v in row.items() if k != "Arrival batch"}
            deliveries[event_id].add(batch)
            if event_id in by_event:
                if by_event[event_id]["_payload"] != payload:
                    conflicts.add(event_id)
                continue
            by_event[event_id] = {**row, "_payload": payload, "_first_batch": batch, "_deliveries": []}
        accepted: dict[str, dict[str, Any]] = {}
        by_request: dict[str, list[dict[str, Any]]] = defaultdict(list)
        by_claim: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for event_id, row in sorted(by_event.items(), key=lambda pair: (pair[1]["_first_batch"], as_datetime_utc(pair[1].get("Activity time (UTC)")) or datetime.min.replace(tzinfo=timezone.utc), pair[0])):
            request_id = str(row.get("Request reference") or "")
            claim_id = str(row.get("Claim reference") or "")
            batch = int_value(row.get("_first_batch"))
            officer = str(row.get("Finance officer") or "")
            employee = next((r for r in self.people.values() if str(r.get("Payee ID") or "") == str(row.get("Payee ID") or "")), None)
            expected_finance = str((employee or {}).get("Finance officer") or "")
            event_time = as_datetime_utc(row.get("Activity time (UTC)"))
            kind = str(row.get("Activity type") or "").lower()
            invalid = []
            if event_id in conflicts:
                invalid.append("event ID is reused with a conflicting payload")
            if not request_id or not claim_id:
                invalid.append("request or claim reference is blank")
            if not employee:
                invalid.append("payee is not in the employee directory")
            if employee and claim_id not in {c["claim_id"] for c in self.claim_records}:
                invalid.append("Finance event references a claim absent from the claim sources")
            if officer != expected_finance:
                invalid.append("Finance actor does not match the directory officer")
            if str(row.get("Currency") or "") != "EUR":
                invalid.append("Finance activity currency is not EUR")
            if event_time is None or event_time > self.case_cutoff:
                invalid.append("Finance event time is missing or beyond the exercise clock")
            if kind not in {"accepted", "settled", "failed", "retry_authorized", "cancellation_requested", "cancelled", "adjustment", "refund", "resolution"}:
                invalid.append("unknown Finance activity type")
            amount = decimal(row.get("Amount (EUR)"))
            obligation = decimal(row.get("Obligation (EUR)"))
            if kind in {"accepted", "settled", "refund"} and amount is not None and amount <= 0:
                invalid.append("Finance amount must be positive")
            if kind in {"accepted", "settled", "refund"} and kind == "settled" and amount is None:
                invalid.append("settled event has no amount")
            if kind == "accepted" and obligation is None:
                invalid.append("accepted event has no obligation amount")
            if kind in {"adjustment", "resolution"} and obligation is None:
                invalid.append(f"{kind} event has no obligation amount")
            if invalid:
                self.add_issue(f"finance-event-invalid-{event_id}", "; ".join(invalid), "FIN-01", "Finance validates or replaces the activity with a correctly bound immutable event.", "finance", request_id or event_id, claim_id or None)
                self.rejected_imports.append({"record_id": event_id, "type": "finance", "reason": "; ".join(invalid), "source_ref": f"travel-registers:Finance activity:{event_id}"})
                continue
            event = {
                "event_id": event_id, "arrival_batch": batch, "type": kind,
                "request_id": request_id, "claim_id": claim_id, "officer": officer,
                "payee": str(row.get("Payee ID") or ""), "currency": "EUR",
                "amount_cents": cents(amount) if amount is not None else None,
                "obligation_cents": cents(obligation) if obligation is not None else None,
                "original_event_id": str(row.get("Original activity reference") or "") or None,
                "reason": str(row.get("Reason") or ""),
                "activity_time": event_time.isoformat().replace("+00:00", "Z") if event_time else None,
                "deliveries": sorted(deliveries[event_id]),
                "source_ref": f"travel-registers:Finance activity:{event_id}",
            }
            accepted[event_id] = event
            by_request[request_id].append(event)
            by_claim[claim_id].append(event)
        self.finance_events = sorted(accepted.values(), key=lambda e: (e["arrival_batch"], e["event_id"]))
        self.finance_admitted_ids = sorted(accepted)
        self.finance_deliveries = deliveries
        for request_id, events in by_request.items():
            settled = {e["event_id"]: e for e in events if e["type"] == "settled"}
            refunded: dict[str, int] = defaultdict(int)
            for event in events:
                if event["type"] != "refund":
                    continue
                original = event["original_event_id"]
                if original not in settled:
                    self.add_issue(f"finance-refund-unmatched-{event['event_id']}", "Refund does not reference a settled transfer on this payment request.", "FIN-01", "Finance links the refund to an admitted settled transfer.", "finance", request_id, event["claim_id"])
                    accepted.pop(event["event_id"], None)
                    if event["event_id"] in self.finance_admitted_ids:
                        self.finance_admitted_ids.remove(event["event_id"])
                    self.rejected_imports.append({"record_id": event["event_id"], "type": "finance", "reason": "refund has no matching settled transfer", "source_ref": event["source_ref"]})
                    continue
                max_refund = settled[original]["amount_cents"] or 0
                if refunded[original] + (event["amount_cents"] or 0) > max_refund:
                    self.add_issue(f"finance-refund-excess-{event['event_id']}", "Confirmed refund exceeds the unrecovered amount of its settled transfer.", "FIN-01", "Finance corrects or resolves the excess refund event.", "finance", request_id, event["claim_id"])
                    accepted.pop(event["event_id"], None)
                    if event["event_id"] in self.finance_admitted_ids:
                        self.finance_admitted_ids.remove(event["event_id"])
                    self.rejected_imports.append({"record_id": event["event_id"], "type": "finance", "reason": "refund exceeds unrecovered settlement", "source_ref": event["source_ref"]})
                    continue
                refunded[original] += event["amount_cents"] or 0
        self.finance_events = [e for e in self.finance_events if e["event_id"] in accepted]
        self.finance_admitted_ids = sorted(accepted)
        final_by_request: dict[str, dict[str, Any]] = {}
        for request_id, events in by_request.items():
            admitted = [e for e in events if e["event_id"] in accepted]
            if not admitted:
                continue
            event_claims = {e["claim_id"] for e in admitted}
            if len(event_claims) != 1:
                self.add_issue(f"finance-request-multiple-claims-{request_id}", "One Finance request ID is linked to more than one claim.", "FIN-01", "Finance identifies the correct obligation and preserves all transfer history.", "finance", request_id)
            settled_total = sum(e["amount_cents"] or 0 for e in admitted if e["type"] == "settled")
            refund_total = sum(e["amount_cents"] or 0 for e in admitted if e["type"] == "refund")
            obligation_events = [e for e in admitted if e["type"] in {"accepted", "adjustment", "resolution"} and e["obligation_cents"] is not None]
            latest_obligation = obligation_events[-1]["obligation_cents"] if obligation_events else None
            latest_type = admitted[-1]["type"]
            final_by_request[request_id] = {
                "request_id": request_id, "claim_id": next(iter(event_claims)),
                "events": admitted, "gross_settled_cents": settled_total,
                "refund_cents": refund_total, "net_paid_cents": max(0, settled_total - refund_total),
                "latest_obligation_cents": latest_obligation, "latest_type": latest_type,
                "settled_ids": [e["event_id"] for e in admitted if e["type"] == "settled"],
                "refund_ids": [e["event_id"] for e in admitted if e["type"] == "refund"],
                "resolution_ids": [e["event_id"] for e in admitted if e["type"] == "resolution"],
            }
        return final_by_request

    def _validate_decision(self, decision: dict[str, Any], subject_row: dict[str, Any], employee_id: str, packet: dict[str, Any] | None, subject_kind: str) -> tuple[bool, str | None, list[str]]:
        expected = {
            "administration": "Administration reviewer", "budget_owner": "Budget owner",
            "supervisor": "Supervisor", "director": "Director",
        }
        role_text = str(decision.get("Review roles") or "")
        roles = [r.strip().lower().replace(" ", "_") for r in re.split(r"[\n,;]+", role_text) if r.strip()]
        reviewer = str(decision.get("Reviewer") or "")
        person = self.people.get(employee_id) or {}
        errors = []
        if not roles:
            errors.append("decision has no review role")
        for role in roles:
            if role not in expected:
                errors.append(f"unknown role {role}")
            elif str(person.get(expected[role]) or "") != reviewer:
                errors.append(f"{reviewer} is not the directory {role}")
        source_versions = str(decision.get("Source revisions") or "")
        if "POL-2026.2" not in source_versions or "SRC-D-3" not in source_versions:
            errors.append("decision does not bind the observed policy and source version")
        if not packet:
            errors.append("decision packet is missing")
        else:
            if str(packet.get("Employee ID") or "") != employee_id:
                errors.append("decision packet employee differs from the subject")
            if subject_kind == "claim":
                if str(packet.get("Trip reference") or "") != str(subject_row.get("trip_id") or ""):
                    errors.append("decision packet trip differs from the claim revision")
                if int_value(packet.get("Trip revision")) != int_value(subject_row.get("trip_revision")):
                    errors.append("decision packet trip revision differs from the claim revision")
                current_trip = self.trips.get(str(subject_row.get("trip_id") or "")) or {}
                if str(packet.get("Permit reference") or "") != str(current_trip.get("Permit reference") or ""):
                    errors.append("decision packet permit differs from the trip record")
                expected_permit_rev = current_trip.get("Permit revision")
                if (packet.get("Permit revision") in (None, "")) != (expected_permit_rev in (None, "")) or (expected_permit_rev not in (None, "") and int_value(packet.get("Permit revision")) != int_value(expected_permit_rev)):
                    errors.append("decision packet permit revision differs from the trip record")
                line_ids = {line["cost_id"] for line in subject_row.get("lines", [])}
                packet_costs = {x.strip() for x in str(packet.get("Expense references") or "").splitlines() if x.strip()}
                if not line_ids.issubset(packet_costs):
                    errors.append("decision packet omits one or more claim expense references")
            else:
                trip_id = str(subject_row.get("Trip reference") or "")
                if str(packet.get("Trip reference") or "") != trip_id:
                    errors.append("permit decision packet has the wrong trip")
                if int_value(packet.get("Trip revision")) != int_value(subject_row.get("Trip revision")):
                    errors.append("permit decision packet has the wrong trip revision")
                if str(packet.get("Permit reference") or "") != str(subject_row.get("Permit reference") or ""):
                    errors.append("permit decision packet has the wrong permit")
                if int_value(packet.get("Permit revision")) != int_value(subject_row.get("Permit revision")):
                    errors.append("permit decision packet has the wrong permit revision")
        return not errors, "\n".join(errors) if errors else None, roles

    def _decision_groups(self, subject_type: str, subject_id: str, revision: int) -> list[dict[str, Any]]:
        return [d for d in self.decisions if str(d.get("Subject type") or "").lower() == subject_type and str(d.get("Subject reference") or "") == subject_id and int_value(d.get("Revision")) == revision]

    def _permit_state(self, trip_id: str, trip: dict[str, Any]) -> dict[str, Any]:
        employee_id = str(trip.get("Employee ID") or "")
        permit_id = str(trip.get("Permit reference") or "")
        permit_revision = int_value(trip.get("Permit revision"))
        international = bool(trip.get("International"))
        commitment = as_date(trip.get("First commitment date"))
        if not international:
            return {"state": "not-required", "decision_ids": [], "timely": True, "reason": "Domestic trip does not require a permit."}
        if not permit_id or not permit_revision:
            return {"state": "unresolved", "decision_ids": [], "timely": False, "reason": "International trip has no complete permit reference/revision."}
        decisions = self._decision_groups("permit", permit_id, permit_revision)
        packet_map = {str(r.get("Decision reference") or ""): r for r in self.tables.get("Review packets", [])}
        valid_decisions = []
        role_outcomes: dict[str, list[str]] = defaultdict(list)
        latest_time = None
        for decision in decisions:
            ok, err, roles = self._validate_decision(decision, trip, employee_id, packet_map.get(str(decision.get("Decision reference") or "")), "permit")
            if not ok:
                self.rejected_imports.append({"record_id": str(decision.get("Decision reference") or ""), "type": "decision", "reason": err, "source_ref": f"travel-registers:Review ledger:{decision.get('Decision reference')}"})
                continue
            valid_decisions.append(decision)
            for role in roles:
                role_outcomes[role].append(str(decision.get("Outcome") or "").lower())
            dt = as_datetime_utc(decision.get("Decision time (UTC)"))
            if dt and (latest_time is None or dt > latest_time):
                latest_time = dt
        required = ["administration", "budget_owner", "supervisor"]
        estimate = decimal(trip.get("Estimate (EUR)"))
        if estimate is not None and estimate > Decimal("1000.00"):
            required.append("director")
        approved = all("approve" in role_outcomes.get(role, []) and not any(x in {"return", "reject"} for x in role_outcomes.get(role, [])) for role in required)
        decision_ids = sorted(str(d.get("Decision reference")) for d in valid_decisions)
        if not commitment:
            return {"state": "not-yet-committed" if approved else "pending", "decision_ids": decision_ids, "timely": approved, "reason": "Blank first commitment date explicitly means no commitment yet."}
        if not approved:
            return {"state": "unapproved", "decision_ids": decision_ids, "timely": False, "reason": "One or more required permit roles have no current valid approval."}
        if latest_time is None:
            return {"state": "unresolved", "decision_ids": decision_ids, "timely": False, "reason": "Permit approvals have no usable UTC decision time."}
        local_approval_date = latest_time.astimezone(self.zone).date()
        timely = local_approval_date < commitment
        return {"state": "approved" if timely else "late", "decision_ids": decision_ids, "timely": timely, "approved_at": latest_time.isoformat().replace("+00:00", "Z"), "reason": "All required roles approved before commitment." if timely else "Approval was not established before the date-only first commitment."}

    def _process_cancellations(self) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
        records = []
        by_target: dict[str, list[dict[str, Any]]] = defaultdict(list)
        all_claim_ids = set(self.claim_history)
        finance_request_by_claim: dict[str, list[str]] = defaultdict(list)
        for req_id, state in self.finance.items():
            finance_request_by_claim[state["claim_id"]].append(req_id)
        for process_id, raw in sorted(self.cancellations.items()):
            affected_ids = sorted({x["claim_id"] for x in raw["affected_revisions"]}, key=natural_key)
            request_ids = sorted({req for cid in affected_ids for req in finance_request_by_claim.get(cid, [])})
            process = {
                k: raw[k] for k in ("cancellation_id", "target_type", "trip_id", "trip_revision", "permit_id", "permit_revision", "status", "admitted_cancellation_event_ids", "requested_at", "confirmed_at", "effective_at", "reason")
            }
            process["affected_claim_ids"] = affected_ids
            process["affected_revisions"] = raw["affected_revisions"]
            process["original_request_ids"] = request_ids
            process["source_deliveries"] = raw["source_deliveries"]
            process["duplicate_delivery_batches"] = raw["duplicate_delivery_batches"]
            process["issue_record_ids"] = self.cancellation_issue_ids.get(process_id, [])[:]
            if process["status"] == "requested":
                process["financial_status"] = "unresolved"
                process["next_owner"] = str((self.people.get(str((self.trips.get(process["trip_id"]) or {}).get("Employee ID") or "")) or {}).get("Supervisor") or "ADMIN-01")
            elif not affected_ids and not request_ids:
                process["financial_status"] = "no-financial-effect"
                process["next_owner"] = None
            else:
                all_closed = True
                for claim_id in affected_ids:
                    claim_state = next((c for c in self.claim_outputs if c["claim_id"] == claim_id), None) if hasattr(self, "claim_outputs") else None
                    if not claim_state or claim_state["status"] not in {"closed-reimbursed", "closed-no-payment", "rejected", "withdrawn"}:
                        all_closed = False
                        break
                process["financial_status"] = "resolved" if all_closed else "unresolved"
                process["next_owner"] = None if all_closed else "FIN-01"
            process["issue_record_ids"] = self.cancellation_issue_ids.get(process_id, [])[:]
            records.append(process)
            by_target[process["trip_id"]].append(process)
        return records, by_target

    def _finance_for_claim(self, claim_id: str) -> dict[str, Any]:
        states = [state for state in self.finance.values() if state["claim_id"] == claim_id]
        return {
            "states": states,
            "gross_settled_cents": sum(s["gross_settled_cents"] for s in states),
            "refund_cents": sum(s["refund_cents"] for s in states),
            "net_paid_cents": sum(s["net_paid_cents"] for s in states),
            "request_ids": sorted(s["request_id"] for s in states),
            "event_ids": sorted({e["event_id"] for s in states for e in s["events"]}),
            "resolution_ids": sorted({x for s in states for x in s["resolution_ids"]}),
        }

    def _applicable_cancellations(self, claim: dict[str, Any]) -> list[dict[str, Any]]:
        trip_id = str(claim.get("trip_id") or "")
        trip = self.trips.get(trip_id) or {}
        trip_rev = int_value(claim.get("trip_revision"))
        permit_id = str(trip.get("Permit reference") or "")
        permit_rev = int_value(trip.get("Permit revision"))
        applicable = []
        for process_id, process in self.cancellations.items():
            if process["trip_id"] != trip_id or process["trip_revision"] != trip_rev:
                continue
            if process["target_type"] == "trip" or (process["target_type"] == "permit" and process["permit_id"] == permit_id and process["permit_revision"] == permit_rev):
                applicable.append(process)
        return applicable

    def _claim_reviews(self, claim: dict[str, Any], amount_cents: int | None, applicable_cancels: list[dict[str, Any]]) -> tuple[list[str], list[str], str | None, bool, bool]:
        claim_id = claim["claim_id"]
        employee_id = str(claim.get("employee_id") or "")
        current_trip = self.trips.get(str(claim.get("trip_id") or "")) or {}
        rev = claim["revision"]
        decisions = self._decision_groups("claim", claim_id, rev)
        packets = {str(r.get("Decision reference") or ""): r for r in self.tables.get("Review packets", [])}
        role_outcomes: dict[str, list[str]] = defaultdict(list)
        decision_ids = []
        rejected_ids = []
        valid_current = []
        for decision in decisions:
            decision_ref = str(decision.get("Decision reference") or "")
            ok, err, roles = self._validate_decision(decision, claim, employee_id, packets.get(decision_ref), "claim")
            packet = packets.get(decision_ref)
            if ok and packet:
                packet_cancels = {x.strip() for x in str(packet.get("Travel cancellation references") or "").splitlines() if x.strip()}
                confirmed_current = {c["cancellation_id"] for c in applicable_cancels if c["status"] == "confirmed"}
                if confirmed_current and not confirmed_current.issubset(packet_cancels):
                    ok = False
                    err = "review packet omits the current confirmed travel cancellation context"
            if not ok:
                rejected_ids.append(decision_ref)
                self.rejected_imports.append({"record_id": decision_ref, "type": "decision", "reason": err, "source_ref": f"travel-registers:Review ledger:{decision_ref}"})
                self.add_issue(f"decision-invalid-{decision_ref}", err or "Invalid decision.", "ADMIN-01", "Operations obtain a valid decision packet bound to the exact subject, revision, actor, roles, and source versions.", "decision", decision_ref, claim_id)
                continue
            valid_current.append(decision)
            decision_ids.append(decision_ref)
            for role in roles:
                role_outcomes[role].append(str(decision.get("Outcome") or "").lower())

        person = self.people.get(employee_id) or {}
        required_roles = ["administration", "budget_owner", "supervisor"]
        if amount_cents is not None and amount_cents > 100000:
            required_roles.append("director")
        missing = []
        rejected = False
        returned = False
        for role in required_roles:
            outcomes = role_outcomes.get(role, [])
            if "reject" in outcomes:
                rejected = True
                continue
            if "return" in outcomes:
                returned = True
                continue
            if "approve" not in outcomes:
                missing.append(role)
                field = {"administration": "Administration reviewer", "budget_owner": "Budget owner", "supervisor": "Supervisor", "director": "Director"}[role]
                owner = str(person.get(field) or "ADMIN-01")
                self.add_issue(f"decision-pending-{claim_id}-r{rev}-{role}", f"Required {role} review response is missing for this claim revision.", owner, f"Receive the {role} decision for {claim_id} revision {rev}.", "decision", claim_id, claim_id, {"blocking": False})
        for decision in valid_current:
            if str(decision.get("Outcome") or "").lower() == "return":
                decision_ref = str(decision.get("Decision reference") or "")
        return sorted(set(decision_ids)), missing, ("rejected" if rejected else "returned" if returned else None), not missing and not rejected and not returned, bool(rejected)

    def _claim_lines(self, claim: dict[str, Any], earlier_by_cost: dict[str, list[tuple[str, dict[str, Any]]]], all_current_line_refs: dict[str, list[str]]) -> tuple[list[dict[str, Any]], int | None, list[str]]:
        claim_id = claim["claim_id"]
        employee_id = str(claim.get("employee_id") or "")
        trip = self.trips.get(str(claim.get("trip_id") or ""))
        trip_end = as_date(trip.get("End date")) if trip else None
        trip_rev_source = int_value(trip.get("Trip revision")) if trip else None
        output_lines = []
        findings = []
        total = 0
        unknown = False
        exception = claim.get("exception")
        cancellation_context = self._applicable_cancellations(claim)
        confirmed_cancellations = [c for c in cancellation_context if c["status"] == "confirmed"]
        pending_cancellations = [c for c in cancellation_context if c["status"] == "requested"]
        for line in claim["lines"]:
            cost_id = line["cost_id"]
            source_ids = [line["source_ref"], f"receipts:{line['receipt_id']}", f"travel-registers:Merchant payments:{cost_id}"]
            line_issues = []
            receipt = self.receipts.get(line["receipt_id"])
            payment_rows = [r for r in self.tables.get("Merchant payments", []) if str(r.get("Expense reference") or "") == cost_id]
            if len(payment_rows) != 1:
                line_issues.append("Merchant payment evidence is missing or duplicated.")
                payment = payment_rows[0] if payment_rows else None
            else:
                payment = payment_rows[0]
            if not receipt:
                line_issues.append("Receipt is missing from the retained receipt source.")
            if receipt:
                comparisons = [
                    (receipt.get("cost_id"), cost_id, "receipt expense ID"),
                    (receipt.get("employee_id"), employee_id, "receipt employee"),
                    (receipt.get("trip_id"), claim.get("trip_id"), "receipt trip"),
                    (receipt.get("currency"), line.get("currency"), "receipt currency"),
                    (receipt.get("gross_amount"), line.get("original_amount"), "receipt gross amount"),
                ]
                for actual, expected, field_name in comparisons:
                    if actual != expected:
                        line_issues.append(f"{field_name} does not match the claim line.")
                if receipt.get("source_ref"):
                    source_ids.append(receipt["source_ref"])
            if payment:
                if str(payment.get("Employee ID") or "") != employee_id or str(payment.get("Trip reference") or "") != str(claim.get("trip_id") or ""):
                    line_issues.append("Merchant payment employee or trip does not match the claim.")
                if str(payment.get("Currency") or "") != str(line.get("currency") or "") or decimal(payment.get("Gross amount")) != line.get("original_amount"):
                    line_issues.append("Merchant payment currency or gross amount does not match the claim.")
                if str(payment.get("Receipt reference") or "") != str(line.get("receipt_id") or ""):
                    line_issues.append("Merchant payment points to a different receipt.")
                if str(payment.get("Payment status") or "").lower() != "settled":
                    line_issues.append("Employee payment is not confirmed settled.")
                paid_date = as_date(payment.get("Paid date"))
                source_ids.append(f"travel-registers:Merchant payments:{payment.get('Transaction reference')}")
            else:
                paid_date = None
            category = receipt.get("category") if receipt else None
            units = receipt.get("units") if receipt else None
            rate = None
            calculated_cents = None
            allowed_original = line.get("original_amount")
            if units is None or units <= 0 or units != units.to_integral_value():
                line_issues.append("Documented units are missing or not a positive integer.")
            if not trip:
                line_issues.append("Trip record is missing.")
            elif int_value(claim.get("trip_revision")) != trip_rev_source:
                line_issues.append("Claim trip revision does not match the trip register revision.")
            if paid_date is None:
                line_issues.append("Employee payment date is unavailable for cap and FX selection.")
            if trip and paid_date and category:
                categories = {"transport", "conference", "lodging", "meals"}
                if category == "personal":
                    category = "personal"
                elif category not in categories:
                    line_issues.append(f"Unknown expense category {category!r}.")

            prior = [(prior_id, prior_line) for prior_id, prior_line in earlier_by_cost.get(cost_id, []) if prior_id != claim_id]
            related = set(claim.get("related_claims", []))
            prior_paid_ids = [prior_id for prior_id, _ in prior if prior_id in related and self._finance_for_claim(prior_id)["net_paid_cents"] > 0]
            if prior_paid_ids:
                source_ids.extend([f"prior-claim:{cid}" for cid in prior_paid_ids])
                for prior_id in prior_paid_ids:
                    source_ids.extend(f"finance:{event}" for event in self._finance_for_claim(prior_id)["event_ids"])
                output_lines.append({
                    "cost_id": cost_id, "source_ids": sorted(set(source_ids)), "status": "excluded", "allowed_cents": 0,
                    "reason": "Previously settled related cost; linked and excluded to prevent duplicate reimbursement.",
                    "category": category, "currency": line.get("currency"), "original_amount": str(line.get("original_amount")),
                    "units": str(units) if units is not None else None, "paid_cents": cents(line["original_amount"] * (decimal(payment.get("Gross amount")) / line["original_amount"])) if payment and line.get("original_amount") else 0,
                    "related_claim_ids": prior_paid_ids,
                })
                continue
            unrelated_prior = [prior_id for prior_id, _ in prior if prior_id not in related]
            if unrelated_prior:
                line_issues.append("Cost ID also appears in another claim but is not linked as an earlier claim.")
                source_ids.extend(f"prior-claim:{cid}" for cid in unrelated_prior)

            if category == "personal":
                line_status = "excluded"
                allowed_original = Decimal("0")
                finding = "Personal purchases have zero entitlement."
            else:
                line_status = "supported"
                allowed_original = line.get("original_amount")
                if category in {"lodging", "meals"} and paid_date and trip:
                    cap_rows = [r for r in self.tables.get("Caps", []) if str(r.get("Destination") or "") == str(trip.get("Destination") or "") and str(r.get("Category") or "") == category and str(r.get("Currency") or "") == str(line.get("currency") or "") and (as_date(r.get("Effective from")) or date.min) <= paid_date <= (as_date(r.get("Effective to")) or date.max)]
                    if len(cap_rows) != 1:
                        line_issues.append("Applicable lodging/meals cap is missing or ambiguous for destination, currency, and payment date.")
                    else:
                        cap = decimal(cap_rows[0].get("Amount per unit"))
                        if cap is None:
                            line_issues.append("Applicable cap amount is not numeric.")
                        else:
                            allowed_original = min(allowed_original, cap * units)
                            source_ids.append(f"travel-registers:Caps:{cap_rows[0].get('Cap reference')}")
                elif category not in {"transport", "conference", "lodging", "meals", "personal"}:
                    line_issues.append("Expense category has no defined cap rule.")
                if paid_date and line.get("currency"):
                    fx_rows = [r for r in self.tables.get("FX", []) if str(r.get("Currency") or "") == str(line.get("currency")) and as_date(r.get("Rate date")) == paid_date]
                    if len(fx_rows) != 1:
                        line_issues.append("Exact payment-date FX rate is missing or ambiguous.")
                        rate = None
                    else:
                        rate = decimal(fx_rows[0].get("EUR per currency unit"))
                        source_ids.append(f"travel-registers:FX:{fx_rows[0].get('Rate reference')}")
                else:
                    rate = None
                if line.get("currency") == "EUR":
                    rate = Decimal("1")
                if rate is not None and allowed_original is not None:
                    calculated_cents = cents(allowed_original * rate)
                else:
                    calculated_cents = None
                finding = "Supported gross amount, applicable cap, and payment-date EUR rate validated." if calculated_cents is not None else "Expense cannot be fully calculated from current evidence."

            deadline = two_month_deadline(trip_end) if trip_end else None
            first_submitted = as_date(line.get("first_submitted_date"))
            if not trip_end:
                line_issues.append("Trip end date is missing for filing deadline calculation.")
            elif not first_submitted:
                line_issues.append("Line first-submitted date is missing.")
            elif first_submitted > deadline:
                covered = (exception or {}).get("covered_issues", [])
                exception_matches = exception and exception.get("claim_id") == claim_id and exception.get("revision") == claim["revision"] and exception.get("cost_id") == cost_id and exception.get("actor") == str((self.people.get(employee_id) or {}).get("Finance officer") or "") and (exception.get("allowed_original") is not None) and "late_filing" in covered
                if exception_matches:
                    source_ids.append(exception["source_ref"])
                    finding += " Finance exception covers late_filing."
                else:
                    line_issues.append(f"Late filing after {deadline.isoformat()} has no matching Finance exception.")

            permit = self._permit_state(str(claim.get("trip_id") or ""), trip or {}) if trip else {"state": "unresolved", "timely": False, "decision_ids": [], "reason": "Trip unavailable."}
            if trip and bool(trip.get("International")) and trip.get("First commitment date") not in (None, "") and not permit.get("timely"):
                finding_type = "late_permit" if permit.get("state") == "late" else "permit_unapproved"
                covered = (exception or {}).get("covered_issues", [])
                exception_matches = exception and exception.get("claim_id") == claim_id and exception.get("revision") == claim["revision"] and exception.get("cost_id") == cost_id and exception.get("actor") == str((self.people.get(employee_id) or {}).get("Finance officer") or "") and finding_type in covered
                if exception_matches:
                    source_ids.append(exception["source_ref"])
                    finding += f" Finance exception covers {finding_type}; the late/unapproved permit fact remains in travel authorization history."
                else:
                    line_issues.append(f"International trip has {finding_type}; a reimbursement waiver is not supplied for this cost.")

            if pending_cancellations:
                line_issues.append("A matching travel cancellation request is awaiting supervisor confirmation; payment readiness is paused.")
            if confirmed_cancellations:
                for cancel in confirmed_cancellations:
                    covered = (exception or {}).get("covered_issues", [])
                    exception_matches = exception and exception.get("claim_id") == claim_id and exception.get("revision") == claim["revision"] and exception.get("cost_id") == cost_id and exception.get("actor") == str((self.people.get(employee_id) or {}).get("Finance officer") or "") and exception.get("cancellation_id") == cancel["cancellation_id"] and "travel_cancellation" in covered and exception.get("allowed_original") is not None
                    if exception_matches:
                        allowed_original = exception["allowed_original"]
                        if line.get("currency") == "EUR":
                            rate = Decimal("1")
                        if rate is not None:
                            calculated_cents = cents(allowed_original * rate)
                            finding += f" Finance exception {exception['source_ref']} supplies cancellation cost disposition for {cancel['cancellation_id']}."
                        source_ids.append(exception["source_ref"])
                    else:
                        line_issues.append(f"Confirmed cancellation {cancel['cancellation_id']} requires exact Finance cost disposition on this claim revision and fresh review.")
                    source_ids.append(f"travel-cancellations:{cancel['cancellation_id']}")
                    if paid_date and cancel.get("effective_at"):
                        cancellation_dt = as_datetime_utc(cancel["effective_at"])
                        if cancellation_dt and paid_date == cancellation_dt.astimezone(self.zone).date():
                            line_issues.append("Payment and cancellation share a date-only boundary; their order cannot be established from the sources.")

            if line_issues:
                line_status = "unresolved"
                line_cents = None
                unknown = True
                for idx, text in enumerate(dict.fromkeys(line_issues)):
                    issue_id = self.add_issue(f"line-{claim_id}-r{claim['revision']}-{cost_id}-{idx+1}", text, employee_id or "ADMIN-01", f"Resolve {cost_id} on {claim_id} revision {claim['revision']} with matching source evidence or authorized Finance input.", "line", cost_id, claim_id, {"claim_revision": claim["revision"], "cost_id": cost_id, "source_ids": sorted(set(source_ids))})
                    findings.append(issue_id)
                reason = "; ".join(dict.fromkeys(line_issues))
            else:
                line_cents = calculated_cents if category != "personal" else 0
                reason = finding
                if line_cents is None:
                    line_status = "unresolved"
                    unknown = True
                    issue_id = self.add_issue(f"line-calc-{claim_id}-r{claim['revision']}-{cost_id}", "Line total could not be calculated.", employee_id or "ADMIN-01", "Resolve missing calculation inputs and recompute the line.", "line", cost_id, claim_id)
                    findings.append(issue_id)
            if line_status == "unresolved":
                total_line = None
            else:
                total_line = line_cents or 0
                total += total_line
            output_line = {
                "cost_id": cost_id, "source_ids": sorted(set(source_ids)), "status": line_status,
                "allowed_cents": line_cents, "reason": reason,
                "category": category, "currency": line.get("currency"),
                "original_amount": str(line.get("original_amount")) if line.get("original_amount") is not None else None,
                "first_submitted_date": line.get("first_submitted_date"), "paid_date": paid_date.isoformat() if paid_date else None,
                "units": str(units) if units is not None else None,
                "exception_ref": exception.get("source_ref") if exception and exception.get("cost_id") == cost_id else None,
                "permit_state": permit.get("state"), "finding_issue_ids": findings[:],
            }
            output_lines.append(output_line)
        return output_lines, None if unknown else total, findings

    def _build_authorizations(self) -> list[dict[str, Any]]:
        results = []
        for trip_id, trip in sorted(self.trips.items(), key=lambda item: natural_key(item[0])):
            state = self._permit_state(trip_id, trip)
            matching = [c for c in self.cancellations.values() if c["trip_id"] == trip_id and c["trip_revision"] == int_value(trip.get("Trip revision"))]
            if any(c["status"] == "confirmed" and c["target_type"] == "trip" for c in matching):
                trip_state = "cancelled"
            elif any(c["status"] == "requested" for c in matching):
                trip_state = "cancellation-requested"
            else:
                trip_state = "active"
            permit_state = state["state"]
            if any(c["status"] == "confirmed" and c["target_type"] == "permit" for c in matching):
                permit_state = "cancelled"
            elif not bool(trip.get("International")):
                permit_state = "not-required"
            results.append({
                "trip_id": trip_id, "trip_revision": int_value(trip.get("Trip revision")),
                "employee_id": str(trip.get("Employee ID") or ""), "destination": str(trip.get("Destination") or ""),
                "international": bool(trip.get("International")), "start_date": as_date(trip.get("Start date")).isoformat() if as_date(trip.get("Start date")) else None,
                "end_date": as_date(trip.get("End date")).isoformat() if as_date(trip.get("End date")) else None,
                "first_commitment_date": as_date(trip.get("First commitment date")).isoformat() if as_date(trip.get("First commitment date")) else None,
                "estimate_cents": cents(decimal(trip.get("Estimate (EUR)"))) if decimal(trip.get("Estimate (EUR)")) is not None else None,
                "permit_id": str(trip.get("Permit reference") or "") or None,
                "permit_revision": int_value(trip.get("Permit revision")) if trip.get("Permit revision") not in (None, "") else None,
                "trip_status": trip_state, "permit_status": permit_state,
                "permit_decision_ids": state["decision_ids"], "permit_reason": state["reason"],
                "source_ids": ["travel-registers:Trips:" + trip_id] + ["travel-registers:Review ledger:" + d for d in state["decision_ids"]],
                "travel_cancellation_ids": [c["cancellation_id"] for c in matching],
            })
        return results

    def _source_counts(self) -> dict[str, int]:
        return {name: len(rows) for name, rows in self.tables.items()}

    def _budget_summary(self) -> list[dict[str, Any]]:
        groups: dict[tuple[str, str, str], dict[str, Any]] = defaultdict(lambda: {"allocation_cents": 0, "gross_commitment_cents": 0, "settled_cents": 0, "refunded_cents": 0, "refs": []})
        for row in self.tables.get("Budget", []):
            key = (str(row.get("Department") or ""), str(row.get("Project") or ""), str(row.get("Budget period") or ""))
            item = groups[key]
            typ = str(row.get("Entry type") or "").lower()
            amount = decimal(row.get("Allocation or commitment (EUR)")) or Decimal("0")
            settled = decimal(row.get("Settled (EUR)")) or Decimal("0")
            refunded = decimal(row.get("Refunded (EUR)")) or Decimal("0")
            if typ == "allocation":
                item["allocation_cents"] += cents(amount)
            elif typ in {"obligation", "commitment"}:
                item["gross_commitment_cents"] += cents(amount)
                item["settled_cents"] += cents(settled)
                item["refunded_cents"] += cents(refunded)
            item["refs"].append(str(row.get("Ledger reference") or ""))
        result = []
        for (department, project, period), values in sorted(groups.items()):
            net_settled = values["settled_cents"] - values["refunded_cents"]
            remaining_commitments = max(0, values["gross_commitment_cents"] - values["settled_cents"])
            result.append({
                "department": department, "project": project, "budget_period": period,
                "allocation_cents": values["allocation_cents"], "net_settled_cents": net_settled,
                "remaining_commitments_cents": remaining_commitments,
                "available_before_current_batch_cents": values["allocation_cents"] - net_settled - remaining_commitments,
                "ledger_refs": sorted(x for x in values["refs"] if x),
                "source": "Budget tab; accepted new requests are reported separately and are not a budget approval.",
            })
        return result

    def build(self) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
        for decision in self.decisions:
            if str(decision.get("Outcome") or "").lower() != "return":
                continue
            claim_id = str(decision.get("Subject reference") or "")
            decision_ref = str(decision.get("Decision reference") or "")
            revision = int_value(decision.get("Revision"))
            current = self.current_claims.get(claim_id)
            repair_complete = bool(current and current["revision"] > revision)
            if not repair_complete:
                self.add_issue(
                    f"return-{decision_ref}",
                    str(decision.get("Repair requested") or decision.get("Reason") or "Review returned for repair."),
                    "ADMIN-01",
                    "Obtain the requested evidence or decision, record its repair owner, then submit a new subject revision for review.",
                    "repair", decision_ref, claim_id,
                    {"claim_revision": revision, "repair_owner": None, "repair_owner_missing": True},
                )
            self.add_issue(
                f"return-owner-missing-{decision_ref}",
                "The return record does not name a repair owner, although the interview requires one.",
                "ADMIN-01",
                "Operations obtain and record the named repair owner; do not infer who performed the repair.",
                "source-quality", decision_ref, claim_id,
                {"claim_revision": revision, "repair_owner": None, "blocking": False},
            )
        all_line_refs: dict[str, list[str]] = defaultdict(list)
        earlier_by_cost: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
        for claim in self.claim_history.values():
            for version in claim:
                for line in version["lines"]:
                    earlier_by_cost[line["cost_id"]].append((version["claim_id"], line))
        # A duplicate inside one current claim is ambiguous, even if its amounts agree.
        for claim in self.current_claims.values():
            count = Counter(line["cost_id"] for line in claim["lines"])
            for cost_id, n in count.items():
                if n > 1:
                    self.add_issue(f"duplicate-cost-{claim['claim_id']}-r{claim['revision']}-{cost_id}", "The same cost ID appears more than once in one claim revision.", "ADMIN-01", "Operations reconcile the duplicate line references before any obligation is proposed.", "claim", claim["claim_id"], claim["claim_id"])

        claim_outputs = []
        claim_work: dict[str, dict[str, Any]] = {}
        for claim_id in sorted(self.current_claims, key=natural_key):
            claim = self.current_claims[claim_id]
            employee_id = str(claim.get("employee_id") or "")
            trip = self.trips.get(str(claim.get("trip_id") or ""))
            if employee_id not in self.people:
                self.add_issue(f"claim-employee-missing-{claim_id}-r{claim['revision']}", "Claim employee is not in the People directory.", "ADMIN-01", "Operations reconcile the claimant identity against the directory.", "claim", claim_id, claim_id)
            if not trip:
                self.add_issue(f"claim-trip-missing-{claim_id}-r{claim['revision']}", "Claim trip is missing from the Trips tab.", "ADMIN-01", "Travel Operations supply the exact trip and revision.", "claim", claim_id, claim_id)
            lines, allowed_cents, line_findings = self._claim_lines(claim, earlier_by_cost, all_line_refs)
            applicable_cancels = self._applicable_cancellations(claim)
            decision_ids, missing_roles, decision_state, all_approved, explicitly_rejected = self._claim_reviews(claim, allowed_cents, applicable_cancels)
            fin = self._finance_for_claim(claim_id)
            current_fin = [s for s in fin["states"]]
            net_paid = fin["net_paid_cents"]
            paid_cents = net_paid
            # Match current obligation to any authoritative Finance accepted/adjusted/resolved amount.
            for request_state in current_fin:
                if request_state["latest_obligation_cents"] is not None and allowed_cents is not None and request_state["latest_obligation_cents"] != allowed_cents:
                    self.add_issue(f"finance-obligation-mismatch-{claim_id}-{request_state['request_id']}-b{self.target_batch}", "Finance obligation differs from the calculated current claim entitlement.", "FIN-01", "Finance confirms or corrects the current obligation for the exact claim revision.", "finance", request_state["request_id"], claim_id, {"calculated_allowed_cents": allowed_cents, "finance_obligation_cents": request_state["latest_obligation_cents"]})

            # A post-acceptance correction/cancellation, adjustment, or late settlement after a Finance cancellation needs resolution.
            claim_arrivals = {v["revision"]: v["arrival_batch"] for v in self.claim_history[claim_id]}
            current_arrival = claim_arrivals.get(claim["revision"], claim["arrival_batch"])
            requires_resolution = False
            trigger_events = []
            for state in current_fin:
                events = state["events"]
                accepted_events = [e for e in events if e["type"] in {"accepted", "settled", "cancellation_requested", "cancelled"}]
                prior_accept_batches = [e["arrival_batch"] for e in accepted_events if e["type"] in {"accepted", "settled"}]
                if any(b < current_arrival for b in prior_accept_batches) and claim["revision"] > 1:
                    requires_resolution = True
                    trigger_events.extend(e["event_id"] for e in accepted_events if e["type"] in {"accepted", "settled"})
                for cancel in applicable_cancels:
                    if cancel["status"] == "confirmed" and any(e["type"] in {"accepted", "settled"} and e["arrival_batch"] < min(int_value(x.get("_row", {}).get("Arrival batch"), self.target_batch) for x in [cancel]) for e in events):
                        requires_resolution = True
                        trigger_events.extend(e["event_id"] for e in events if e["type"] in {"accepted", "settled"})
                if any(e["type"] in {"adjustment", "refund"} for e in events):
                    requires_resolution = True
                    trigger_events.extend(e["event_id"] for e in events if e["type"] in {"adjustment", "refund"})
                if any(e["type"] == "cancelled" for e in events) and any(e["type"] == "settled" and e["arrival_batch"] > next((x["arrival_batch"] for x in events if x["type"] == "cancelled"), 0) for e in events):
                    requires_resolution = True
                    trigger_events.extend(e["event_id"] for e in events if e["type"] in {"cancelled", "settled"})
            resolution_ids = fin["resolution_ids"]
            if requires_resolution and not resolution_ids:
                req_id = (fin["request_ids"] or [f"REQ-{claim_id}"])[0]
                self.add_issue(f"finance-resolution-required-{claim_id}-r{claim['revision']}", "A material change or post-payment adjustment occurred after Finance accepted/cancelled the request; current Finance resolution is missing.", "FIN-01", "Finance supplies an explicit resolution for the exact current obligation and preserves the original transfers.", "finance", req_id, claim_id, {"trigger_event_ids": sorted(set(trigger_events))})
            elif requires_resolution and resolution_ids:
                resolution_events = [e for state in current_fin for e in state["events"] if e["event_id"] in resolution_ids]
                matching = [e for e in resolution_events if e["obligation_cents"] == allowed_cents and e["claim_id"] == claim_id]
                if not matching:
                    self.add_issue(f"finance-resolution-mismatch-{claim_id}-r{claim['revision']}", "Finance resolution is not bound to the current calculated obligation.", "FIN-01", "Finance issues a resolution for the current claim revision and amount.", "finance", (fin["request_ids"] or [f"REQ-{claim_id}"])[0], claim_id)

            # Payment request drafts are proposals. Reuse source request identity whenever Finance has one.
            request_ids = fin["request_ids"] or ([f"REQ-{claim_id}"] if allowed_cents and allowed_cents > 0 and all_approved else [])
            cancelled_ids = {e["request_id"] for state in current_fin for e in state["events"] if e["type"] == "cancelled"}
            canceled_requests = request_ids and all(r in cancelled_ids for r in request_ids)
            no_financial_issue = not any(self.issues[i].get("kind") == "finance" for i in self.claim_issue_ids.get(claim_id, []) if i in self.issues)
            claim_issue_records = [self.issues[i] for i in self.claim_issue_ids.get(claim_id, []) if i in self.issues]
            blocking_claim_issues = [i for i in claim_issue_records if i.get("blocking", True)]
            all_confirmed_cancellation_resolved = True
            for cancel in applicable_cancels:
                if cancel["status"] == "requested":
                    all_confirmed_cancellation_resolved = False
                if cancel["status"] == "confirmed" and lines and not any("travel_cancellation" in (claim.get("exception") or {}).get("covered_issues", []) and (claim.get("exception") or {}).get("cancellation_id") == cancel["cancellation_id"] for _ in [0]):
                    # A later version may have no line waiver, so actual line findings are authoritative.
                    if any(line["status"] == "unresolved" and f"{cancel['cancellation_id']}" in line["reason"] for line in lines):
                        all_confirmed_cancellation_resolved = False

            if explicitly_rejected and net_paid == 0 and not requires_resolution:
                status = "rejected"
                reason = "Authorized reviewer rejected this exact claim revision; no payment is admitted."
                next_owner = None
            elif allowed_cents == 0 and net_paid == 0 and not self.claim_issue_ids.get(claim_id):
                status = "closed-no-payment"
                reason = "No reimbursable amount remains and there is no unresolved financial effect."
                next_owner = None
            elif allowed_cents is None or blocking_claim_issues or decision_state == "returned" or not all_confirmed_cancellation_resolved:
                status = "held"
                reason = "Current claim facts or a required repair/decision remain unresolved."
                next_owner = self.issues[self.claim_issue_ids[claim_id][0]]["owner"] if self.claim_issue_ids.get(claim_id) else "ADMIN-01"
            elif decision_state == "rejected" and net_paid > 0:
                status = "held"
                reason = "A rejection conflicts with existing paid activity; Finance resolution is required before closure."
                next_owner = "FIN-01"
            elif not all_approved:
                status = "pending"
                reason = "Claim checks are complete; one or more required human decisions are pending."
                next_owner = next((self.issues[i]["owner"] for i in self.claim_issue_ids.get(claim_id, []) if i in self.issues and self.issues[i].get("kind") == "decision"), "ADMIN-01")
            elif requires_resolution and not resolution_ids:
                status = "held"
                reason = "Finance must resolve the post-acceptance change or adjustment before closure."
                next_owner = "FIN-01"
            elif net_paid > (allowed_cents or 0):
                status = "held"
                reason = "Net paid exceeds the current authorized obligation; Finance resolution is required."
                next_owner = "FIN-01"
                self.add_issue(f"overpayment-{claim_id}-r{claim['revision']}", "Net confirmed paid amount exceeds the current authorized obligation.", "FIN-01", "Finance resolves the overpayment and any required recovery without erasing prior transfers.", "finance", (fin["request_ids"] or [f"REQ-{claim_id}"])[0], claim_id)
            elif allowed_cents == net_paid and net_paid > 0 and all_approved and no_financial_issue and all_confirmed_cancellation_resolved and not blocking_claim_issues:
                status = "closed-reimbursed"
                reason = "Current approvals and obligation reconcile to net confirmed transfers; required Finance resolutions are present."
                next_owner = None
            elif canceled_requests and net_paid < (allowed_cents or 0):
                status = "held"
                reason = "Finance cancelled the request; a later transfer or replacement request requires status confirmation and resolution."
                next_owner = "FIN-01"
            elif request_ids and net_paid < (allowed_cents or 0):
                status = "pending"
                reason = "Current obligation is not fully settled; only a supplied Finance outcome can establish payment."
                next_owner = "FIN-01"
            elif all_approved:
                status = "ready"
                reason = "Current checks and required approvals are complete; payment remains a human Finance action."
                next_owner = "FIN-01" if allowed_cents and allowed_cents > 0 else None
            else:
                status = "pending"
                reason = "Required current human review is pending."
                next_owner = "ADMIN-01"

            balance = (allowed_cents - net_paid) if allowed_cents is not None else None
            claim_ids = sorted(set(self.claim_issue_ids.get(claim_id, [])))
            claim_obj = {
                "claim_id": claim_id, "revision": claim["revision"], "trip_id": str(claim.get("trip_id") or ""),
                "trip_revision": int_value(claim.get("trip_revision")), "status": status,
                "lines": lines, "allowed_cents": allowed_cents, "paid_cents": paid_cents,
                "balance_cents": balance, "decision_ids": decision_ids,
                "next_owner": next_owner, "reason": reason, "issue_record_ids": claim_ids,
                "employee_id": employee_id, "submission_date": claim.get("submitted_date"),
                "arrival_batch": claim["arrival_batch"], "source_ref": claim["source_ref"],
                "related_claims": claim.get("related_claims", []), "request_ids": request_ids,
                "finance_event_ids": fin["event_ids"], "gross_settled_cents": fin["gross_settled_cents"],
                "refund_cents": fin["refund_cents"], "finance_resolution_ids": resolution_ids,
                "requires_finance_resolution": requires_resolution, "finance_resolution_satisfied": bool(resolution_ids) if requires_resolution else True,
                "applicable_travel_cancellation_ids": [c["cancellation_id"] for c in applicable_cancels],
                "finance_disposition": "net paid reconciles" if balance == 0 else "open obligation" if balance is not None and balance > 0 else "unknown",
            }
            claim_outputs.append(claim_obj)
            claim_work[claim_id] = {"source": claim, "output": claim_obj, "reviews_approved": all_approved, "decision_state": decision_state}

        self.claim_outputs = claim_outputs
        cancellation_rows, _ = self._process_cancellations()
        requests = self._build_requests(claim_outputs)
        for row in cancellation_rows:
            row["original_request_ids"] = sorted({req for claim in claim_outputs if claim["claim_id"] in row["affected_claim_ids"] for req in claim.get("request_ids", [])})
            row["issue_record_ids"] = sorted(set(self.cancellation_issue_ids.get(row["cancellation_id"], [])))
            if row["status"] == "confirmed" and row["affected_claim_ids"]:
                relevant = [c for c in claim_outputs if c["claim_id"] in row["affected_claim_ids"] and c["trip_id"] == row["trip_id"]]
                row["financial_status"] = "resolved" if relevant and all(c["balance_cents"] == 0 and c["status"] == "closed-reimbursed" for c in relevant) else "unresolved"
                row["next_owner"] = None if row["financial_status"] == "resolved" else "FIN-01"
        self.cancellation_outputs = cancellation_rows

        for process in cancellation_rows:
            process["affected_claim_ids"] = sorted({r["claim_id"] for r in process.get("affected_revisions", [])}, key=natural_key)
        self._finalize_issue_statuses(claim_outputs)
        snapshot = {
            "schema_version": "travel-claim-snapshot/2", "run_id": self.run_dir.name,
            "batch_id": str(self.target_batch), "predecessor": None,
            "source_binding": {"path": "sources.json", "sha256": self.source_hash},
            "claims": claim_outputs, "requests": requests,
            "travel_cancellations": cancellation_rows,
            "admitted_event_ids": sorted(set(self.finance_admitted_ids)),
            "issues": sorted(self.issues.values(), key=lambda i: i["record_id"]),
            "travel_authorizations": self._build_authorizations(),
            "decision_history": self._decision_history(),
            "finance_event_history": self.finance_events,
            "rejected_imports": sorted(self.rejected_imports, key=lambda x: (x.get("type", ""), x.get("record_id", ""))),
            "budget_summary": self._budget_summary(),
            "source_row_counts": self._source_counts(),
            "case_clock": self.manifest["case_clock"],
            "source_version": self.manifest["source_version"],
        }
        return snapshot, claim_outputs, requests

    def _decision_history(self) -> list[dict[str, Any]]:
        rows = []
        for decision in self.decisions:
            rows.append({
                "decision_id": str(decision.get("Decision reference") or ""),
                "arrival_batch": int_value(decision.get("Arrival batch")),
                "subject_type": str(decision.get("Subject type") or ""),
                "subject_id": str(decision.get("Subject reference") or ""),
                "revision": int_value(decision.get("Revision")),
                "roles": str(decision.get("Review roles") or "").splitlines(),
                "actor": str(decision.get("Reviewer") or ""),
                "outcome": str(decision.get("Outcome") or ""),
                "reason": str(decision.get("Reason") or ""),
                "source_versions": str(decision.get("Source revisions") or "").splitlines(),
                "decision_time": to_json_value(decision.get("Decision time (UTC)")),
                "source_ref": f"travel-registers:Review ledger:{decision.get('Decision reference')}",
            })
        return rows

    def _build_requests(self, claim_outputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        requests = []
        by_claim = {c["claim_id"]: c for c in claim_outputs}
        used: dict[str, dict[str, Any]] = {}
        for state in self.finance.values():
            claim_id = state["claim_id"]
            claim = by_claim.get(claim_id)
            if not claim:
                continue
            request_id = state["request_id"]
            events = state["events"]
            kinds = [e["type"] for e in events]
            latest_type = state["latest_type"]
            if latest_type == "settled":
                req_status = "settled" if claim["status"] == "closed-reimbursed" else "held"
            elif latest_type == "cancelled":
                req_status = "cancelled"
            elif latest_type == "cancellation_requested":
                req_status = "cancel-pending"
            elif latest_type == "failed":
                req_status = "held"
            elif latest_type == "retry_authorized":
                req_status = "accepted"
            elif "accepted" in kinds:
                req_status = "accepted"
            else:
                req_status = "proposed"
            amount = claim["allowed_cents"] if claim["allowed_cents"] is not None else state["latest_obligation_cents"]
            if amount is None:
                amount = state["latest_obligation_cents"] or 0
            used[request_id] = {
                "request_id": request_id, "claim_id": claim_id, "revision": claim["revision"],
                "amount_cents": int(amount), "payee": str(next((p.get("Payee ID") for p in self.people.values() if p.get("Employee ID") == claim.get("employee_id")), claim.get("employee_id") or "")),
                "currency": "EUR", "status": req_status, "decision_ids": claim["decision_ids"],
                "finance_event_ids": [e["event_id"] for e in events],
            }
        for claim in claim_outputs:
            if not claim["request_ids"] and claim["allowed_cents"] and claim["allowed_cents"] > 0 and claim["status"] in {"ready", "pending"}:
                request_id = f"REQ-{claim['claim_id']}"
                used[request_id] = {
                    "request_id": request_id, "claim_id": claim["claim_id"], "revision": claim["revision"],
                    "amount_cents": claim["allowed_cents"],
                    "payee": str(next((p.get("Payee ID") for p in self.people.values() if p.get("Employee ID") == claim.get("employee_id")), claim.get("employee_id") or "")),
                    "currency": "EUR", "status": "proposed", "decision_ids": claim["decision_ids"], "finance_event_ids": [],
                }
        for request_id, row in sorted(used.items()):
            if row["amount_cents"] < 0:
                self.add_issue(f"request-negative-{request_id}", "Payment request amount is negative.", "FIN-01", "Finance resolves the obligation before a proposal is prepared.", "finance", request_id, row["claim_id"])
                row["amount_cents"] = 0
                row["status"] = "held"
            requests.append(row)
        return requests

    def _finalize_issue_statuses(self, claims: list[dict[str, Any]]) -> None:
        open_ids = set(self.issues)
        for claim in claims:
            claim["issue_record_ids"] = sorted(set(claim.get("issue_record_ids", [])) & open_ids)
            if claim["issue_record_ids"] and claim["status"] == "closed-reimbursed":
                # Preserve financial reconciliation while exposing a non-financial source/repair defect.
                nonfinancial = [self.issues[i] for i in claim["issue_record_ids"] if self.issues[i].get("kind") in {"source-quality", "repair"}]
                blocking = [self.issues[i] for i in claim["issue_record_ids"] if self.issues[i].get("kind") not in {"source-quality", "repair"}]
                if blocking:
                    claim["status"] = "held"
                    claim["reason"] = "Financial facts reconcile, but an open current authorization or Finance issue prevents closure."
                    claim["next_owner"] = blocking[0]["owner"]
                elif nonfinancial:
                    claim["reason"] += " A historical repair-owner source gap remains in the Operations queue."


def load_previous_snapshot(run_dir: Path, batch: int) -> tuple[dict[str, Any] | None, Path | None]:
    if batch == 1:
        return None, None
    previous = run_dir / "batches" / f"{batch-1}.json"
    if not previous.is_file():
        raise PackageError(f"Batch {batch} requires predecessor snapshot {previous.relative_to(ROOT)}")
    return json.loads(previous.read_text(encoding="utf-8-sig")), previous


def generate_queue(snapshot: dict[str, Any], previous_queue: dict[str, Any] | None) -> dict[str, Any]:
    current = {i["record_id"]: i for i in snapshot["issues"]}
    history = list((previous_queue or {}).get("history", []))
    old_open = {i["record_id"]: i for i in (previous_queue or {}).get("open_items", [])}
    current_batch = int(snapshot["batch_id"])
    history_ids = {(h.get("record_id"), h.get("action"), h.get("batch_id")) for h in history}
    for record_id, issue in current.items():
        action = "opened" if record_id not in old_open else "updated" if any(old_open[record_id].get(k) != issue.get(k) for k in ("reason", "owner", "resolution_needed")) else None
        if action and (record_id, action, current_batch) not in history_ids:
            history.append({"record_id": record_id, "action": action, "batch_id": current_batch, "subject_id": issue.get("subject_id"), "reason": issue.get("reason"), "owner": issue.get("owner"), "source_ids": issue.get("source_ids", [])})
    for record_id, issue in old_open.items():
        if record_id not in current and (record_id, "resolved", current_batch) not in history_ids:
            history.append({"record_id": record_id, "action": "resolved", "batch_id": current_batch, "subject_id": issue.get("subject_id"), "reason": "The matching evidence or current authorized response arrived; unrelated work items remain open.", "owner": issue.get("owner")})
    return {
        "run_id": snapshot["run_id"], "batch_id": snapshot["batch_id"],
        "open_items": snapshot["issues"],
        "history": sorted(history, key=lambda x: (int(x.get("batch_id", 0)), x.get("record_id", ""), x.get("action", ""))),
    }


def render_claims_csv(claims: list[dict[str, Any]]) -> bytes:
    from io import StringIO
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=CLAIM_FIELDS, lineterminator="\n")
    writer.writeheader()
    for claim in claims:
        row = {key: claim.get(key) for key in CLAIM_FIELDS}
        for key, value in row.items():
            if value is None:
                row[key] = ""
        writer.writerow(row)
    return stream.getvalue().encode("utf-8")


def render_report(snapshot: dict[str, Any], queue: dict[str, Any], claims_csv_path: str = "claims.csv") -> bytes:
    statuses = Counter(c["status"] for c in snapshot["claims"])
    allowed = sum(c["allowed_cents"] or 0 for c in snapshot["claims"])
    paid = sum(c["paid_cents"] or 0 for c in snapshot["claims"])
    open_issues = queue["open_items"]
    cancellation_counts = Counter(c["status"] for c in snapshot["travel_cancellations"])
    no_claim = [c for c in snapshot["travel_cancellations"] if not c["affected_claim_ids"]]
    lines = [
        "# Project D operations handoff", "",
        f"- Run: {snapshot['run_id']}", f"- Arrival batch: {snapshot['batch_id']}",
        f"- Source version: {snapshot['source_version']}",
        f"- Case clock: {snapshot['case_clock']['date']} ({snapshot['case_clock']['timezone']})",
        f"- Source manifest SHA-256: {snapshot['source_binding']['sha256']}",
        f"- Current claims: {len(snapshot['claims'])}; recorded allowed total: €{allowed / 100:,.2f}; net confirmed paid total: €{paid / 100:,.2f}.",
        "",
        "## Claim states", "",
        "| State | Count |", "|---|---:|",
    ]
    for status in sorted(statuses):
        lines.append(f"| {status} | {statuses[status]} |")
    lines.extend(["", "The allowed total includes only lines with known calculations; unknown lines remain blank in claims.csv. A Finance request is a proposal, and accepted, failed, or cancelled requests do not establish a transfer.", "", "## Material batch changes", ""])
    previous_path = RUNS / snapshot["run_id"] / "batches" / f"{int(snapshot['batch_id'])-1}.json"
    if previous_path.is_file():
        previous = json.loads(previous_path.read_text(encoding="utf-8-sig"))
        before = {c["claim_id"]: c for c in previous.get("claims", [])}
        changed = []
        for claim in snapshot["claims"]:
            old = before.get(claim["claim_id"])
            if old and (old["revision"], old["status"], old["allowed_cents"], old["paid_cents"]) != (claim["revision"], claim["status"], claim["allowed_cents"], claim["paid_cents"]):
                changed.append((claim, old))
            elif not old:
                changed.append((claim, None))
        if changed:
            for claim, old in changed[:80]:
                if old:
                    details = []
                    if old["revision"] != claim["revision"]:
                        details.append(f"revision r{old['revision']}→r{claim['revision']}")
                    if old["status"] != claim["status"]:
                        details.append(f"status {old['status']}→{claim['status']}")
                    if old["allowed_cents"] != claim["allowed_cents"]:
                        before_allowed = "unknown" if old["allowed_cents"] is None else f"€{old['allowed_cents']/100:,.2f}"
                        after_allowed = "unknown" if claim["allowed_cents"] is None else f"€{claim['allowed_cents']/100:,.2f}"
                        details.append(f"allowed {before_allowed}→{after_allowed}")
                    if old["paid_cents"] != claim["paid_cents"]:
                        details.append(f"net paid €{old['paid_cents']/100:,.2f}→€{claim['paid_cents']/100:,.2f}")
                    lines.append(f"- {claim['claim_id']}: " + "; ".join(details) + ".")
                else:
                    lines.append(f"- {claim['claim_id']}: first claim record arrived in batch {snapshot['batch_id']} at revision {claim['revision']}.")
        else:
            lines.append("No claim state changes detected from the predecessor snapshot.")
        lines.extend([f"", f"Predecessor: batches/{int(snapshot['batch_id'])-1}.json (hash-bound by the snapshot)."])
    else:
        lines.append("First snapshot for this run; predecessor is null.")
    lines.extend(["", "## Travel cancellations", "", f"Processes: {len(snapshot['travel_cancellations'])}; states: " + (", ".join(f"{k}={v}" for k, v in sorted(cancellation_counts.items())) or "none") + "."])
    if snapshot["travel_cancellations"]:
        lines.extend(["", "| Process | Target | Trip / revision | Permit / revision | State | Financial state | Affected claims |", "|---|---|---|---|---|---|---|"])
        for c in snapshot["travel_cancellations"]:
            permit = f"{c['permit_id']} / {c['permit_revision']}" if c["permit_id"] else "—"
            lines.append(f"| {c['cancellation_id']} | {c['target_type']} | {c['trip_id']} / {c['trip_revision']} | {permit} | {c['status']} | {c['financial_status']} | {', '.join(c['affected_claim_ids']) or 'none'} |")
    if no_claim:
        lines.append("")
        lines.append("No-claim cancellation processes: " + ", ".join(c["cancellation_id"] for c in no_claim) + ". No claim rows were invented.")
    lines.extend(["", "## Financial and operational work remaining", ""])
    if open_issues:
        by_owner: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for issue in open_issues:
            by_owner[str(issue.get("owner") or "Unassigned")].append(issue)
        lines.extend(["### Work grouped by owner", "", "| Owner | Open items | Work types |", "|---|---:|---|"])
        for owner, items in sorted(by_owner.items()):
            kinds = ", ".join(f"{kind} ({count})" for kind, count in sorted(Counter(i.get("kind", "other") for i in items).items()))
            lines.append(f"| {owner} | {len(items)} | {kinds} |")
        lines.extend(["", "### Individual open items", ""])
        for issue in open_issues:
            lines.append(f"- **{issue['record_id']}** — {issue['reason']} Owner: {issue['owner']}. Next: {issue['resolution_needed']}")
    else:
        lines.append("No open repair or reconciliation issues are recorded in this snapshot.")
    pending_requests = [r for r in snapshot["requests"] if r["status"] not in {"settled", "cancelled"}]
    lines.extend(["", f"Open repair queue: repair-queue.json ({len(open_issues)} open items; {len(queue['history'])} recorded queue changes).", "", "### Finance request states", ""])
    if pending_requests:
        for r in pending_requests:
            lines.append(f"- {r['request_id']} ({r['claim_id']} r{r['revision']}): {r['status']}, €{r['amount_cents']/100:,.2f}; Finance events: {', '.join(r.get('finance_event_ids', [])) or 'none'}.")
    else:
        lines.append("No open Finance requests.")
    lines.extend(["", "## Deliverables and source scope", "", f"- Current claim table: {claims_csv_path}", f"- Current snapshot: batches/{snapshot['batch_id']}.json", "- Repair queue: repair-queue.json", "- Source reads: all five native locations are bound in sources.json; retained pages/tabs and hashes are recorded there.", "- Snapshots retain only Finance IDs in admitted_event_ids; cancellation IDs remain in travel_cancellations.", "", "## Limits", "", "This is a deterministic local exercise processor. Reviewer judgment, exception authority, travel booking, communication, and money movement remain human-owned. Rejected imports and open issues are not treated as approvals. The source-data exceptions and known package gaps are visible above.", ""])
    return "\n".join(lines).encode("utf-8")


def validate_snapshot(snapshot: dict[str, Any], schema_path: Path) -> None:
    try:
        import jsonschema  # type: ignore
    except ImportError as exc:
        raise PackageError("jsonschema is required to validate snapshot.schema.json; install requirements.txt") from exc
    schema = json.loads(schema_path.read_text(encoding="utf-8-sig"))
    jsonschema.Draft202012Validator.check_schema(schema)
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(snapshot), key=lambda e: list(e.absolute_path))
    if errors:
        details = "\n".join(f"/{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in errors[:20])
        raise PackageError(f"Snapshot schema validation failed:\n{details}")
    issue_ids = {i["record_id"] for i in snapshot["issues"]}
    for claim in snapshot["claims"]:
        if not set(claim.get("issue_record_ids", [])).issubset(issue_ids):
            raise PackageError(f"Claim {claim['claim_id']} references a missing issue record")
        if len(claim["decision_ids"]) != len(set(claim["decision_ids"])):
            raise PackageError(f"Claim {claim['claim_id']} repeats a decision ID")
    if len(snapshot["admitted_event_ids"]) != len(set(snapshot["admitted_event_ids"])):
        raise PackageError("Duplicate Finance event ID in admitted_event_ids")
    for request in snapshot["requests"]:
        if request["currency"] != "EUR" or request["amount_cents"] < 0:
            raise PackageError(f"Invalid request payload: {request['request_id']}")
    for cancel in snapshot["travel_cancellations"]:
        if len(cancel["admitted_cancellation_event_ids"]) != len(set(cancel["admitted_cancellation_event_ids"])):
            raise PackageError(f"Duplicate cancellation event ID in {cancel['cancellation_id']}")


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(data)
    temp.replace(path)


def run(args: argparse.Namespace) -> int:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", args.run_id):
        raise PackageError("run-id must use lowercase letters, digits, and hyphens")
    if args.batch not in {1, 2, 3, 4}:
        raise PackageError("batch must be 1, 2, 3, or 4")
    run_dir = RUNS / args.run_id
    batch_dir = run_dir / "batches"
    target_path = batch_dir / f"{args.batch}.json"
    if not run_dir.is_dir():
        raise PackageError(f"Run folder does not exist: {run_dir.relative_to(ROOT)}")
    if args.replay:
        if not target_path.is_file():
            raise PackageError(f"Cannot replay batch {args.batch}: sealed snapshot does not exist")
    else:
        if target_path.exists():
            raise PackageError(f"Batch {args.batch} is already sealed; use --replay or create a new run ID")
        later = [n for n in range(args.batch + 1, 5) if (batch_dir / f"{n}.json").exists()]
        if later:
            raise PackageError(f"Cannot append batch {args.batch} after later snapshots exist: {later}; create a new run ID")
    previous_snapshot, previous_path = load_previous_snapshot(run_dir, args.batch)
    processor = Processor(run_dir, args.batch)
    snapshot, claims, requests = processor.build()
    if previous_path:
        snapshot["predecessor"] = {"path": f"batches/{args.batch-1}.json", "sha256": sha256(previous_path)}
    validate_snapshot(snapshot, ROOT / "snapshot.schema.json")
    queue_path = run_dir / "repair-queue.json"
    previous_queue = json.loads(queue_path.read_text(encoding="utf-8-sig")) if queue_path.is_file() and previous_snapshot else None
    queue = generate_queue(snapshot, previous_queue)
    csv_bytes = render_claims_csv(claims)
    report_bytes = render_report(snapshot, queue)
    output_bytes = {
        target_path: jdump(snapshot), queue_path: jdump(queue),
        run_dir / "claims.csv": csv_bytes, run_dir / "report.md": report_bytes,
    }
    if args.replay:
        mismatches = []
        for path, content in output_bytes.items():
            if not path.is_file() or path.read_bytes() != content:
                mismatches.append(str(path.relative_to(ROOT)))
        if mismatches:
            raise PackageError("Replay differs from sealed output; no files were rewritten. Create a new run ID. Differences: " + ", ".join(mismatches))
        print(f"Replay verified: run {args.run_id}, batch {args.batch}; sealed outputs unchanged.")
        print(f"Claims {len(claims)}, issues {len(snapshot['issues'])}, cancellations {len(snapshot['travel_cancellations'])}, Finance events {len(snapshot['admitted_event_ids'])}.")
        return 0
    for path, content in output_bytes.items():
        atomic_write(path, content)
    status_counts = Counter(c["status"] for c in claims)
    print(f"Processed run {args.run_id}, batch {args.batch}.")
    print(f"Claims {len(claims)} ({', '.join(f'{k}={v}' for k, v in sorted(status_counts.items()))}).")
    print(f"Finance events admitted {len(snapshot['admitted_event_ids'])}; cancellation processes {len(snapshot['travel_cancellations'])}; open issues {len(snapshot['issues'])}.")
    print(f"Wrote {target_path.relative_to(ROOT)}, claims.csv, report.md, and repair-queue.json.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--batch", required=True, type=int)
    parser.add_argument("--replay", action="store_true", help="verify an existing sealed batch without rewriting it")
    args = parser.parse_args()
    try:
        return run(args)
    except (PackageError, OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
