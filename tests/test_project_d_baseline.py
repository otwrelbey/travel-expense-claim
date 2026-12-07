"""Regression checks for source-backed Project D edge cases."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.process_claims import render_report
from scripts.prepare_run import PreflightError
from scripts.run_batches import contiguous_prefix
from scripts.verify_run import verify


ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "artifacts" / "runs" / "baseline-20261206"


def read_snapshot(batch: int) -> dict:
    return json.loads((RUN / "batches" / f"{batch}.json").read_text(encoding="utf-8-sig"))


class BaselineRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.snapshots = {batch: read_snapshot(batch) for batch in range(1, 5)}
        cls.final = cls.snapshots[4]
        cls.claims = {claim["claim_id"]: claim for claim in cls.final["claims"]}
        cls.events = {event["event_id"]: event for event in cls.final["finance_event_history"]}
        cls.cancellations = {item["cancellation_id"]: item for item in cls.final["travel_cancellations"]}
        cls.issues = {item["record_id"]: item for item in cls.final["issues"]}

    def test_bundle_and_snapshot_chain(self) -> None:
        self.assertEqual(verify("baseline-20261206", 4), (4, 121))

    def test_material_revision_and_dependent_reviews(self) -> None:
        c09 = self.claims["C09"]
        self.assertEqual((c09["revision"], c09["trip_id"], c09["status"]), (2, "T09B", "closed-reimbursed"))
        self.assertTrue(all(decision.endswith("-3") for decision in c09["decision_ids"]))
        batch_two_c09 = next(c for c in self.snapshots[2]["claims"] if c["claim_id"] == "C09")
        self.assertEqual(batch_two_c09["revision"], 1)

    def test_failed_finance_event_is_not_a_transfer(self) -> None:
        failed = self.events["F-C17-1"]
        self.assertEqual(failed["type"], "failed")
        self.assertEqual(self.claims["C17"]["paid_cents"], 10_000)
        batch_two_c17 = next(c for c in self.snapshots[2]["claims"] if c["claim_id"] == "C17")
        self.assertEqual(batch_two_c17["paid_cents"], 0)
        self.assertEqual(self.events["F-C17-3"]["type"], "settled")

    def test_financial_closure_and_missing_resolution(self) -> None:
        c19 = self.claims["C19"]
        self.assertEqual((c19["revision"], c19["status"], c19["allowed_cents"], c19["paid_cents"]), (3, "closed-reimbursed", 8_000, 8_000))
        self.assertEqual(self.events["F-C19-1"]["amount_cents"], 10_000)
        self.assertEqual(self.events["F-C19-3"]["amount_cents"], 2_000)
        self.assertEqual(self.events["F-C19-4"]["obligation_cents"], 8_000)
        self.assertEqual(self.claims["C18"]["status"], "held")
        self.assertIn("ISS-finance-resolution-required-C18-r2", self.issues)

    def test_duplicate_related_cost_is_excluded(self) -> None:
        c24_lines = {line["cost_id"]: line for line in self.claims["C24"]["lines"]}
        self.assertEqual(c24_lines["COST-03"]["status"], "excluded")
        self.assertIn("C03", c24_lines["COST-03"]["related_claim_ids"])
        self.assertEqual(self.claims["C24"]["paid_cents"], 5_000)

    def test_permit_and_trip_cancellation_scope(self) -> None:
        self.assertEqual(self.cancellations["TC121"]["target_type"], "permit")
        self.assertEqual(self.cancellations["TC121"]["financial_status"], "resolved")
        self.assertEqual(self.cancellations["TC122"]["affected_claim_ids"], [])
        self.assertEqual(self.cancellations["TC122"]["admitted_cancellation_event_ids"], ["TC122-requested", "TC122-confirmed"])

    def test_returns_stay_separate_when_repair_owner_is_missing(self) -> None:
        c21 = self.issues["ISS-return-D-C21-1-claim-budget_owner-1"]
        c09_owner_gap = self.issues["ISS-return-owner-missing-D-C09-1-claim-budget_owner-1"]
        self.assertEqual(c21["owner"], "ADMIN-01")
        self.assertIsNone(c21["repair_owner"])
        self.assertTrue(c21["repair_owner_missing"])
        self.assertFalse(c09_owner_gap["blocking"])
        self.assertNotEqual(c21["subject_id"], c09_owner_gap["subject_id"])

    def test_report_shows_only_actual_field_changes_and_owner_workload(self) -> None:
        queue = json.loads((RUN / "repair-queue.json").read_text(encoding="utf-8-sig"))
        report = render_report(self.final, queue).decode("utf-8")
        self.assertIn("C18: net paid €0.00→€100.00.", report)
        self.assertNotIn("C18: revision/status/amount/payment changed from r2 held to r2 held", report)
        self.assertIn("C19: revision r2→r3; status held→closed-reimbursed; allowed unknown→€80.00; net paid €100.00→€80.00.", report)
        self.assertIn("### Work grouped by owner", report)
        self.assertIn("### Individual open items", report)

    def test_batch_runner_accepts_only_a_contiguous_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            batch_dir = Path(temporary)
            (batch_dir / "1.json").touch()
            (batch_dir / "2.json").touch()
            self.assertEqual(contiguous_prefix(batch_dir), 2)
            (batch_dir / "4.json").touch()
            with self.assertRaises(PreflightError):
                contiguous_prefix(batch_dir)

    def test_batch_runner_resumes_then_leaves_a_complete_run_unchanged(self) -> None:
        with tempfile.TemporaryDirectory(prefix="test-workflow-", dir=RUN.parent) as temporary:
            run_dir = Path(temporary)
            run_id = run_dir.name
            shutil.copytree(RUN / "sources", run_dir / "sources")
            manifest = json.loads((RUN / "sources.json").read_text(encoding="utf-8-sig"))
            manifest["run_id"] = run_id
            manifest["source_version"] = "TEST-ONLY offline replay of baseline-20261206"
            (run_dir / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

            for through in (2, 4):
                result = subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "run_batches.py"), "--run-id", run_id, "--through-batch", str(through)],
                    cwd=ROOT, text=True, capture_output=True, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue((run_dir / "batches" / f"{through}.json").is_file())

            snapshot_hashes = {
                batch: (run_dir / "batches" / f"{batch}.json").read_bytes()
                for batch in range(1, 5)
            }
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "run_batches.py"), "--run-id", run_id, "--through-batch", "4"],
                cwd=ROOT, text=True, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("already sealed; leaving them unchanged", result.stdout)
            self.assertEqual(snapshot_hashes, {batch: (run_dir / "batches" / f"{batch}.json").read_bytes() for batch in range(1, 5)})


if __name__ == "__main__":
    unittest.main()
