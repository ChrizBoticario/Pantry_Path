"""Fresh-process, isolated end-to-end scenario. Run after feature verification."""
import argparse
import hashlib
import http.client
import json
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def hashes():
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (ROOT / "code").rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/dry-run.json")
    args = parser.parse_args()
    completed = []
    process = None
    with tempfile.TemporaryDirectory(prefix="pantrypath-dry-") as work:
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        token = ""
        session_id = ""
        def request(method, path, data=None, expected=200):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            headers = {"Content-Type": "application/json", "X-Pantry-Token": token, "X-Pantry-Session": session_id}
            conn.request(method, path, body=json.dumps(data).encode() if data is not None else None, headers=headers)
            response = conn.getresponse()
            content = response.read()
            status, content_type = response.status, response.getheader("Content-Type", "")
            conn.close()
            assert status == expected, (method, path, status, content)
            return json.loads(content) if "application/json" in content_type else content
        def launch():
            nonlocal process
            process = subprocess.Popen([sys.executable, str(ROOT / "code/run.py"), "--port", str(port)], cwd=work, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(process.communicate()[1].decode(errors="replace"))
                try:
                    return request("GET", "/api/state")
                except (OSError, http.client.HTTPException):
                    time.sleep(0.05)
            raise RuntimeError("Local server did not start")
        def stop():
            nonlocal process
            if process:
                process.terminate()
                process.communicate(timeout=5)
                process = None
        try:
            state = launch()
            token = state["token"]
            session_id = state["session"]
            assert state["lots"] == []
            completed.append("Fresh session launched from an unrelated working directory starts empty")
            request("GET", "/")
            lot = request("POST", "/api/lots", dict(name="Dry-run rice", quantity="1000", unit="g", category="Grains", location="Pantry", date_type="none", date_value="", notes="Synthetic exact-oracle fixture"))["result"]
            path = f'/api/lots/{lot["id"]}'
            request("PATCH", path, dict(version=1, name="Dry-run brown rice"))
            for kind, amount, reason in (("consumed", "300", "Cooking"), ("discarded", "200", "Spoiled")):
                request("POST", path + "/movements", dict(kind=kind, quantity=amount, reason=reason))
            state = request("GET", "/api/state")
            expected = {"consumed": "300", "discarded": "200", "remaining": "500", "discard_share": 40.0}
            assert state["stats"]["g"] == expected, state
            observed = state["stats"]["g"]
            completed.append("1000 g -> 300 g used + 200 g discarded + 500 g remaining; discard share 40%")
            request("POST", path + "/movements", dict(kind="consumed", quantity="501", reason="Invalid overdraw"), 409)
            assert request("GET", "/api/state")["lots"][0]["remaining"] == "500"
            completed.append("Overdraw rejected without stock/history mutation")
            shop = request("POST", "/api/shopping", dict(name="Lentils", note="500 g"))["result"]
            request("PATCH", f'/api/shopping/{shop["id"]}', dict(done=True))
            backup = request("GET", "/api/backup")
            ledger = request("GET", "/api/export.csv")
            assert b"Dry-run brown rice" in ledger
            completed.append("Shopping completion, complete JSON backup and CSV ledger exported")
            bad = json.loads(json.dumps(backup))
            bad["lots"][0]["remaining"] = 0
            request("POST", "/api/restore", bad, 400)
            assert request("GET", "/api/state")["lots"][0]["remaining"] == "500"
            request("POST", path + "/movements", dict(kind="consumed", quantity="100", reason="After backup"))
            old_token = token
            request("POST", "/api/restore", backup)
            request("POST", path + "/movements", dict(kind="consumed", quantity="1", reason="Stale tab"), 403)
            state = request("GET", "/api/state")
            token = state["token"]
            assert token != old_token and state["stats"]["g"] == expected and len(state["movements"]) == 2
            completed.append("Malformed restore rejected; valid restore recovers exact ledger and invalidates stale writes")
            timings = []
            for _ in range(100):
                started = time.perf_counter()
                request("GET", "/api/state")
                timings.append((time.perf_counter() - started) * 1000)
            prior_session = session_id
            request("POST", "/api/session/close", {})
            session_id = ""
            state = request("GET", "/api/state")
            token, session_id = state["token"], state["session"]
            assert state["lots"] == [] and session_id != prior_session
            completed.append("Closing a browser session deletes its pantry; a new session starts empty")
            stop()
            state = launch()
            assert state["lots"] == [] and state["shopping"] == []
            completed.append("A fresh server process also starts with empty records")
            # Defined state-only baseline; not an execution of FoodSaveShare or a competitor.
            oracle = (300, 200, 500)
            baseline_options = ((1000, 0, 0), (0, 1000, 0), (0, 0, 1000))
            baseline_error = min(sum(abs(a - b) for a, b in zip(option, oracle)) for option in baseline_options)
            result = dict(result="pass", completed_at=datetime.now(timezone.utc).isoformat(),
                          environment=dict(python=sys.version.split()[0], synthetic=True, network="loopback only", runtime_dependencies=0),
                          steps=completed, expected=expected, observed=observed,
                          baseline=dict(description="Defined all-or-nothing three-state accounting baseline; not a competitor execution", metric="minimum L1 allocation error across used/discarded/remaining in g", baseline_error=baseline_error, system_error=0),
                          read_performance=dict(samples=100, median_ms=round(statistics.median(timings), 3), p95_ms=round(sorted(timings)[94], 3), max_ms=round(max(timings), 3)),
                          limitations=["No measured household waste-reduction or usability result", "No runtime head-to-head against external products"], source_hashes=hashes())
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            (args.output.parent / "dry-run-backup.json").write_text(json.dumps(backup, indent=2) + "\n", encoding="utf-8")
            (args.output.parent / "dry-run-ledger.csv").write_bytes(ledger)
            print(json.dumps(result, indent=2))
        finally:
            stop()


if __name__ == "__main__":
    main()
