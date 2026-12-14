import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "evaluate.py"


class TestEvaluationCli(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.fixture = self.root / "comparison.json"
        self.key = "test-evaluation-key"
        self.requests = []
        self.responses = {"基线 案例": "OK", "当前 案例": "OK"}

        class Handler(BaseHTTPRequestHandler):
            def log_message(handler, *_args):
                pass

            def do_POST(handler):
                request = json.loads(handler.rfile.read(int(handler.headers["Content-Length"])))
                self.requests.append((handler.path, handler.headers.get("Authorization"), request))
                text = self.responses[request["messages"][-1]["content"]]
                if text is None:
                    handler.send_error(503)
                    return
                payload = json.dumps({"choices": [{"message": {"content": text}}]}).encode()
                handler.send_response(200)
                handler.send_header("Content-Type", "application/json")
                handler.send_header("Content-Length", str(len(payload)))
                handler.end_headers()
                handler.wfile.write(payload)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        self.base = f"http://127.0.0.1:{server.server_port}/v1"
        self.data = {
            "format": "promptbuilder-comparison", "version": 1, "prompt_id": "desktop-id",
            "prompt_name": "发布检查", "system": "你是编辑。",
            "baseline": {"id": "r1", "saved_at": "", "label": "历史版本", "body": "基线 {{输入}}"},
            "current": {"body": "当前 {{输入}}"},
            "cases": [{"id": "case1", "name": "案例", "check": "contains", "expect": "OK",
                       "values": {"输入": "案例"}}],
            "model": {"name": "ignored", "base_url": "http://invalid"},
        }
        self.fixture.write_text(json.dumps(self.data), encoding="utf-8-sig")

    def cli(self, *args, key=True):
        data_dir = self.root / "desktop-data"
        env = {**os.environ, "PROMPTBUILDER_EVAL_API_KEY": self.key if key else "",
               "PROMPTBUILDER_DATA_DIR": str(data_dir), "NO_PROXY": "127.0.0.1"}
        completed = subprocess.run(
            [sys.executable, "-S", str(SCRIPT), str(self.fixture), "--model", "test-model",
             "--base-url", self.base, *args],
            env=env, cwd=self.root, capture_output=True, text=True, encoding="utf-8", timeout=20,
        )
        self.assertFalse(data_dir.exists())
        self.assertNotIn(self.key, completed.stdout + completed.stderr)
        return completed

    def test_reports_regression_and_uses_explicit_model(self):
        self.responses["当前 案例"] = "BAD"
        report = self.root / "report.json"
        completed = self.cli("--json-out", str(report))
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertEqual(completed.stdout, "")
        raw = report.read_text(encoding="utf-8")
        self.assertNotIn(self.key, raw)
        result = json.loads(raw)
        self.assertEqual(result["summary"]["regression"], 1)
        self.assertEqual(result["fixture"]["model"]["name"], "test-model")
        self.assertEqual(result["results"][0]["baseline"]["match"], "pass")
        self.assertEqual(result["results"][0]["current"]["match"], "fail")
        self.assertEqual([request[2]["messages"][1]["content"] for request in self.requests],
                         ["基线 案例", "当前 案例"])
        for path, auth, request in self.requests:
            self.assertEqual(path, "/v1/chat/completions")
            self.assertEqual(auth, f"Bearer {self.key}")
            self.assertEqual(request["temperature"], 0)
            self.assertEqual(request["messages"][0], {"role": "system", "content": self.data["system"]})

    def test_success_and_provider_error_both_produce_stdout_report(self):
        for output, code, change in (("OK", 0, "unchanged"), (None, 2, "error")):
            with self.subTest(code=code):
                self.responses["当前 案例"] = output
                completed = self.cli()
                self.assertEqual(completed.returncode, code, completed.stderr)
                self.assertEqual(json.loads(completed.stdout)["summary"][change], 1)

    def test_rejects_invalid_configuration_and_protects_fixture(self):
        for args, key in (((), False), (("--json-out", str(self.fixture)), True)):
            completed = self.cli(*args, key=key)
            self.assertEqual(completed.returncode, 2, completed.stderr)
            self.assertEqual(completed.stdout, "")
        self.assertEqual(json.loads(self.fixture.read_text(encoding="utf-8-sig")), self.data)
        self.fixture.write_text("{}", encoding="utf-8")
        self.assertEqual(self.cli().returncode, 2)
        self.assertEqual(self.requests, [])

    def test_fixture_retains_size_limit_independent_of_backups(self):
        original = self.fixture.read_bytes()
        self.fixture.write_bytes(original + b" " * (8 * 1024 * 1024))
        completed = self.cli()
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn("cannot read fixture", completed.stderr)
        self.assertEqual(self.requests, [])
