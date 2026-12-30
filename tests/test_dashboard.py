"""Validate the shipped report and the offline rendering contract."""
import json
from pathlib import Path
import re
import unittest

from build import ROOT, render


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "reports/review.json").read_text(encoding="utf-8"))

    def test_preview_matches_report_and_ui(self):
        self.assertEqual(render(self.data), (ROOT / "index.html").read_text(encoding="utf-8"))
        self.assertNotRegex(render(self.data), r'(?i)(src|href)="https?://')

    def test_html_in_a_data_cell_remains_data(self):
        self.data["findings"][0]["evidence"] = 'Próba </script><h1>123</h1>'
        page = render(self.data)
        self.assertNotIn("<h1>123</h1>", page)
        payload = re.search(r'id="snapshot">(.*?)</script>', page, re.S).group(1)
        self.assertEqual(json.loads(payload), self.data)

    def test_each_finding_maps_to_one_control_and_one_id(self):
        codes = [item["id"] for item in self.data["controls"]]
        ids = [item["id"] for item in self.data["findings"]]
        self.assertEqual(len(set(ids)), len(ids))
        for row in self.data["findings"]:
            self.assertEqual(codes.count(row["control"]), 1)
            self.assertIn(row["status"], {"Open", "Closed"})
