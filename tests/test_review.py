"""Run from the project root using python -m unittest discover -v."""
import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from review import ROOT, review, write_reports


class BatchReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = shutil.copytree(ROOT / "data", Path(tmp.name) / "data")

    def change(self, table, column, match, **changes):
        path = self.data / f"{table}.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        row, = [r for r in rows if r[column] == match]
        row.update(changes)
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    def flags(self, job):
        return {f["control"]: f for f in review(self.data)["findings"] if f["subject"] == job}

    def test_population_and_distinct_jobs(self):
        result = review(self.data)
        self.assertEqual((result["population"], result["attempts"], result["evidence_records"]), (30, 33, 21))
        self.assertEqual(result["tested"], {"MF01": 5, "MF02": 4, "MF03": 30, "MF04": 13})
        initial = result["findings"]
        current = [f for f in initial if f["status"] == "Open"]
        self.assertEqual((len(initial), len(current)), (10, 7))
        self.assertEqual(len({f["id"] for f in initial}), 10)
        self.assertEqual(len({f["subject"] for f in initial}), 6)
        self.assertEqual(len({f["subject"] for f in current}), 5)

    def test_midnight_and_late_receipt_are_distinct(self):
        flags = self.flags("PAYPOST")
        self.assertIn("17 min", flags["MF01"]["evidence"])
        self.assertEqual(flags["MF01"]["status"], "Open")
        self.assertEqual(flags["MF02"]["status"], "Closed")
        self.assertNotIn("APR-851", flags["MF02"]["evidence"])
        self.assertIn("APR-851", flags["MF02"]["retest"])
        times = [e["time"] for e in flags["MF02"]["events"]]
        self.assertLess(times.index("23:56"), times.index("00:09"))
        self.assertLess(times.index("06:00"), times.index("06:40"))

    def test_escalation_limit_and_cutoff_are_inclusive(self):
        self.assertEqual(self.flags("VATPOST"), {})
        self.change("evidence", "reference", "INC-860",
                    occurred="2026-12-19T02:26Z", received="2026-12-19T02:26Z")
        self.change("schedule", "job", "VATPOST", cutoff="2026-12-19T02:49Z")
        self.assertEqual(set(self.flags("VATPOST")), {"MF01", "MF03"})

    def test_warning_requires_explicit_acceptance(self):
        self.assertEqual(self.flags("AUDRPT"), {})
        self.change("schedule", "job", "AUDRPT", accepted="RC00")
        self.assertEqual(set(self.flags("AUDRPT")), {"MF01", "MF03"})

    def test_successful_retry_can_still_have_control_failures(self):
        flags = self.flags("CARDCLR")
        self.assertEqual(set(flags), {"MF02", "MF04"})
        self.assertIn("8,448", flags["MF04"]["evidence"])
        self.assertIn("8,450", flags["MF04"]["evidence"])
        self.assertEqual(flags["MF02"]["status"], "Open")
        self.assertTrue(any("RC04 (exception)" in e["text"] for e in flags["MF02"]["events"]))

    def test_approval_at_restart_is_too_late(self):
        self.change("evidence", "reference", "APR-851", occurred="2026-12-19T00:14Z")
        self.assertEqual(self.flags("PAYPOST")["MF02"]["status"], "Open")

    def test_lead_cannot_approve_own_retry(self):
        self.change("runs", "run_id", "J04011", operator="LEAD1")
        self.assertEqual(self.flags("PAYPOST")["MF02"]["status"], "Open")

    def test_receipt_at_handover_is_visible(self):
        self.change("evidence", "reference", "INC-856", received="2026-12-19T06:00Z")
        self.assertEqual(set(self.flags("GLMERGE")), {"MF03"})

    def test_late_check_is_not_timely_evidence(self):
        self.assertEqual(self.flags("FXEXPORT")["MF04"]["status"], "Closed")
        self.change("evidence", "reference", "CTL-859", occurred="2026-12-19T06:01Z")
        self.assertEqual(self.flags("FXEXPORT")["MF04"]["status"], "Open")

    def test_zero_is_a_valid_manifest_count(self):
        self.change("schedule", "job", "FXEXPORT", expected_rows="0")
        self.change("evidence", "reference", "CTL-859", rows="0")
        self.assertEqual(self.flags("FXEXPORT")["MF04"]["status"], "Closed")

    def test_missing_run_preserves_scheduled_population(self):
        issue = self.flags("ACCTSUM")["MF03"]
        self.assertIn("No run", issue["evidence"])
        self.assertEqual(issue["status"], "Open")

    def test_failed_output_skips_total_check(self):
        self.change("schedule", "job", "RISKETL", expected_rows="100")
        self.assertEqual(set(self.flags("RISKETL")), {"MF01", "MF03"})

    def test_invalid_evidence_reference(self):
        self.change("evidence", "reference", "CTL-859", run_id="UNKNOWN")
        with self.assertRaisesRegex(ValueError, "Unknown evidence"):
            review(self.data)

    def test_receipt_cannot_predate_event(self):
        self.change("evidence", "reference", "CTL-859", received="2026-12-19T04:51Z")
        with self.assertRaisesRegex(ValueError, "Invalid timestamps"):
            review(self.data)

    def test_duplicate_run(self):
        self.change("runs", "run_id", "J04010", run_id="J04011")
        with self.assertRaisesRegex(ValueError, "duplicate run"):
            review(self.data)

    def test_overlapping_attempts(self):
        self.change("runs", "run_id", "J04011", started="2026-12-18T23:55Z")
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            review(self.data)

    def test_outputs_are_reproducible(self):
        out = self.data.parent / "reports"
        data = review(self.data)
        write_reports(data, out)
        self.assertEqual(json.loads((out / "review.json").read_text(encoding="utf-8")), data)
        with (out / "findings.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([r["id"] for r in rows], [r["id"] for r in data["findings"]])
