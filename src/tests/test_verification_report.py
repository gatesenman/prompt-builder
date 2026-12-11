import json
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import _write_json


class VerificationReportTests(unittest.TestCase):
    def test_concurrent_window_reports_leave_complete_json(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "verify-ui.json"
            versions = [{"events": [i] * (i + 128), "pages_ok": True} for i in range(24)]
            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(lambda payload: _write_json(str(report), payload), versions))
            self.assertIn(json.loads(report.read_text(encoding="utf-8")), versions)
            self.assertEqual(list(report.parent.iterdir()), [report])
