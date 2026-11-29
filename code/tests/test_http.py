import concurrent.futures
import http.client
import json
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inventory import Inventory
from server import PantryServer


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.inv = Inventory(Path(self.tmp.name) / "http.sqlite3")
        self.server = PantryServer(("127.0.0.1", 0), self.inv)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        initial = self.request("GET", "/api/state")[2]
        self.token, self.session_id = initial["token"], initial["session"]
        self.inv = self.server.open_session(self.session_id)[1]["inventory"]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.tmp.cleanup()

    def request(self, method, path, data=None, headers=None, raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        merged = {}
        if getattr(self, "session_id", None):
            merged["X-Pantry-Session"] = self.session_id
        if method != "GET":
            merged.update({"Content-Type": "application/json", "X-Pantry-Token": getattr(self, "token", "")})
        merged.update(headers or {})
        body = raw if raw is not None else json.dumps(data if data is not None else {}).encode() if method != "GET" else None
        conn.request(method, path, body=body, headers=merged)
        response = conn.getresponse()
        content = response.read()
        result = json.loads(content) if "application/json" in response.getheader("Content-Type", "") and content else content
        answer = response.status, dict(response.getheaders()), result
        conn.close()
        if path == "/api/state" and answer[0] == 200:
            self.session_id, self.token = answer[2]["session"], answer[2]["token"]
        return answer

    def create(self, **extra):
        lot = dict(name="HTTP rice", quantity="1000", unit="g", category="Grains", location="Pantry", date_type="none", date_value="", notes="")
        lot.update(extra)
        status, _, result = self.request("POST", "/api/lots", lot)
        self.assertEqual(status, 200, result)
        return result["result"]

    def test_assets_security_headers_and_fixed_routes(self):
        for path, content_type in (("/", "text/html"), ("/app.js", "text/javascript"), ("/styles.css", "text/css")):
            status, headers, body = self.request("GET", path)
            self.assertEqual(status, 200)
            self.assertTrue(headers["Content-Type"].startswith(content_type))
            self.assertGreater(len(body), 100)
            self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        for path in ("/../inventory.py", "/%2e%2e/inventory.py", "/api/missing"):
            self.assertEqual(self.request("GET", path)[0], 404)

    def test_full_http_stock_and_exports(self):
        lot = self.create()
        path = f'/api/lots/{lot["id"]}'
        self.assertEqual(self.request("PATCH", path, dict(version=1, name="Edited rice"))[0], 200)
        for kind, amount in (("consumed", "300"), ("discarded", "200")):
            self.assertEqual(self.request("POST", path + "/movements", dict(kind=kind, quantity=amount, reason="HTTP test"))[0], 200)
        self.assertEqual(self.request("GET", "/api/state")[2]["lots"][0]["remaining"], "500")
        status, headers, backup = self.request("GET", "/api/backup")
        self.assertEqual(status, 200)
        self.assertIn("attachment", headers["Content-Disposition"])
        self.assertEqual(len(backup["movements"]), 2)
        status, headers, csv = self.request("GET", "/api/export.csv")
        self.assertEqual(status, 200)
        self.assertIn(b"Edited rice", csv)

    def test_write_boundary(self):
        for headers, expected in (({"X-Pantry-Token": ""}, 403), ({"Origin": "https://hostile.example"}, 403), ({"Host": "hostile.example"}, 403), ({"Content-Type": "text/plain"}, 415)):
            self.assertEqual(self.request("POST", "/api/lots", {}, headers)[0], expected)
        self.assertEqual(self.request("GET", "/api/state", headers={"Host": "hostile.example"})[0], 403)
        self.assertEqual(self.request("POST", "/api/lots", raw=b"{broken")[0], 400)
        self.assertEqual(self.request("POST", "/api/lots", raw=b'{"quantity":NaN}')[0], 400)
        self.assertEqual(self.request("POST", "/api/lots", raw=b"[]")[0], 400)
        # Header-only probe avoids Windows resetting a connection still uploading a rejected body.
        self.assertEqual(self.request("POST", "/api/lots", raw=b"", headers={"Content-Length": str(2 * 1024 * 1024 + 1)})[0], 413)
        self.assertEqual(self.request("GET", "/api/state")[2]["lots"], [])

    def test_shopping_http(self):
        row = self.request("POST", "/api/shopping", dict(name="Beans", note="400 g"))[2]["result"]
        path = f'/api/shopping/{row["id"]}'
        self.assertEqual(self.request("PATCH", path, dict(done=True))[0], 200)
        self.assertTrue(self.request("GET", "/api/state")[2]["shopping"][0]["done"])
        self.assertEqual(self.request("DELETE", path)[0], 200)
        self.assertEqual(self.request("DELETE", path)[0], 404)
        self.assertEqual(self.request("POST", "/api/lots/999/movements", dict(kind="consumed", quantity="1", reason="Meal"))[0], 404)

    def test_restore_invalidates_stale_tab_writes(self):
        self.create()
        backup = self.request("GET", "/api/backup")[2]
        backup["lots"][0]["name"] = "Different food"
        old_token = self.token
        self.assertEqual(self.request("POST", "/api/restore", backup)[0], 200)
        self.assertEqual(self.request("POST", "/api/lots/1/movements", dict(kind="consumed", quantity="1", reason="Stale tab"), {"X-Pantry-Token": old_token})[0], 403)
        self.token = self.request("GET", "/api/state")[2]["token"]
        self.assertNotEqual(self.token, old_token)
        self.assertEqual(self.request("POST", "/api/lots/1/movements", dict(kind="consumed", quantity="1", reason="Fresh tab"))[0], 200)

    def test_failed_restore_keeps_data_and_token(self):
        self.create()
        old = self.request("GET", "/api/backup")[2]
        bad = json.loads(json.dumps(old))
        bad["lots"][0]["remaining"] = 1
        self.assertEqual(self.request("POST", "/api/restore", bad)[0], 400)
        self.assertEqual(self.request("GET", "/api/backup")[2]["lots"], old["lots"])
        self.assertEqual(self.request("GET", "/api/state")[2]["token"], self.token)

    def test_snapshot_and_token_share_restore_generation(self):
        self.create(name="Old rice")
        backup = self.request("GET", "/api/backup")[2]
        backup["lots"][0]["name"] = "Replacement food"
        snapshot_taken, release_snapshot, restore_started = threading.Event(), threading.Event(), threading.Event()
        original_state = self.inv.state
        def paused_state():
            data = original_state()
            snapshot_taken.set()
            self.assertTrue(release_snapshot.wait(3))
            return data
        def restore_request():
            restore_started.set()
            return self.request("POST", "/api/restore", backup)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            with patch.object(self.inv, "state", side_effect=paused_state):
                read = pool.submit(self.request, "GET", "/api/state")
                self.assertTrue(snapshot_taken.wait(2))
                restore = pool.submit(restore_request)
                self.assertTrue(restore_started.wait(2))
                try:
                    with self.assertRaises(concurrent.futures.TimeoutError):
                        restore.result(timeout=0.15)
                finally:
                    release_snapshot.set()
                old_view = read.result(timeout=2)[2]
                self.assertEqual(restore.result(timeout=2)[0], 200)
        self.assertEqual(old_view["lots"][0]["name"], "Old rice")
        self.assertEqual(old_view["token"], self.token)
        status = self.request("POST", "/api/lots/1/movements", dict(kind="consumed", quantity="300", reason="Old snapshot"), {"X-Pantry-Token": old_view["token"]})[0]
        self.assertEqual(status, 403)
        self.assertEqual(self.request("GET", "/api/state")[2]["lots"][0]["remaining"], "1000")

    def test_http_concurrent_overdraw(self):
        lot = self.create(quantity="10")
        def take(_):
            return self.request("POST", f'/api/lots/{lot["id"]}/movements', dict(kind="consumed", quantity="7", reason="Concurrent"))[0]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(take, range(2))), [200, 409])
        self.assertEqual(self.request("GET", "/api/state")[2]["lots"][0]["remaining"], "3")

    def test_sessions_are_isolated_and_close_discards_data(self):
        lot = self.create(name="Private session rice")
        original_session = self.session_id
        original_token = self.token
        other_state = self.request("GET", "/api/state", headers={"X-Pantry-Session": ""})[2]
        # Starting without a session header always creates a separate empty pantry.
        self.assertEqual(other_state["lots"], [])
        self.assertNotEqual(other_state["session"], original_session)
        closed_session = original_session
        self.assertEqual(self.request("POST", "/api/session/close", {}, {"X-Pantry-Session": closed_session, "X-Pantry-Token": original_token})[0], 200)
        self.assertIsNotNone(self.server.open_session(closed_session)[1], "A reload should resume the same tab session")
        self.assertEqual(self.request("POST", "/api/session/close", {}, {"X-Pantry-Session": closed_session, "X-Pantry-Token": original_token})[0], 200)
        time.sleep(2.1)
        self.assertIsNone(self.server.open_session(closed_session)[1])
        self.assertEqual(lot["name"], "Private session rice")


if __name__ == "__main__":
    unittest.main()
