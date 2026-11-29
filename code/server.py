"""Loopback-only HTTP boundary for PantryPath."""
import hmac
import json
import logging
import re
import secrets
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from inventory import Conflict, Invalid, Missing

MAX_BODY = 2 * 1024 * 1024
ASSETS = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/styles.css": ("styles.css", "text/css; charset=utf-8")}


class PantryServer(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, address, inventory, demo=False):
        if address[0] != "127.0.0.1":
            raise ValueError("PantryPath binds only to 127.0.0.1")
        self.inventory, self.demo = inventory, demo
        self.token = secrets.token_urlsafe(32)
        self.write_lock = threading.RLock()
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    server_version = "PantryPath/1.0"
    def log_message(self, fmt, *args):
        # Do not print submitted payloads or arbitrary client-controlled paths.
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def send(self, status, body, content_type="application/json; charset=utf-8", download=None):
        if not isinstance(body, bytes):
            body = json.dumps(body, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
        self.end_headers()
        self.wfile.write(body)

    def guard(self, write=False):
        port = self.server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if self.headers.get("Host") not in allowed:
            self.send(403, dict(error="Invalid host"))
            return False
        origin = self.headers.get("Origin")
        if origin is not None and origin not in {f"http://{host}" for host in allowed}:
            self.send(403, dict(error="Cross-origin request rejected"))
            return False
        if write:
            if self.headers.get_content_type() != "application/json":
                self.send(415, dict(error="Use application/json"))
                return False
            token = self.headers.get("X-Pantry-Token", "")
            if not hmac.compare_digest(token, self.server.token):
                self.send(403, dict(error="Missing or expired write token; reload the page"))
                return False
        return True

    def do_GET(self):
        if not self.guard():
            return
        path = urlsplit(self.path).path
        if path in ASSETS:
            name, content_type = ASSETS[path]
            self.send(200, (Path(__file__).parent / "static" / name).read_bytes(), content_type)
        elif path == "/favicon.ico":
            self.send(204, b"", "image/x-icon")
        elif path == "/api/state":
            # Bind the displayed snapshot and its write generation atomically.
            with self.server.write_lock:
                payload = dict(**self.server.inventory.state(), token=self.server.token, demo=self.server.demo)
            self.send(200, payload)
        elif path == "/api/backup":
            self.send(200, self.server.inventory.backup(), download="pantrypath-backup.json")
        elif path == "/api/export.csv":
            self.send(200, self.server.inventory.csv().encode("utf-8-sig"), "text/csv; charset=utf-8", "pantrypath-ledger.csv")
        else:
            self.send(404, dict(error="Not found"))

    def mutate(self):
        # Token check and execution share a lock so a restore cannot race a stale write.
        with self.server.write_lock:
            self.mutate_locked()

    def mutate_locked(self):
        if not self.guard(True):
            return
        try:
            length = self.headers.get("Content-Length", "")
            if not length.isdigit() or not 1 <= int(length) <= MAX_BODY or self.headers.get("Transfer-Encoding"):
                self.send(413, dict(error="JSON body must be between 1 byte and 2 MB"))
                return
            body = self.rfile.read(int(length))
            if len(body) != int(length):
                raise Invalid("Incomplete request body")
            try:
                data = json.loads(body.decode("utf-8"), parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
            except (ValueError, UnicodeError, RecursionError):
                raise Invalid("Malformed JSON") from None
            path = urlsplit(self.path).path
            inv, method = self.server.inventory, self.command
            match = re.fullmatch(r"/api/(lots|shopping)/([1-9][0-9]{0,15})(/movements)?", path)
            if method == "POST" and path == "/api/lots":
                result = inv.add_lot(data)
            elif method == "POST" and path == "/api/shopping":
                result = inv.add_shopping(data)
            elif method == "POST" and path == "/api/restore":
                inv.restore(data)
                self.server.token = secrets.token_urlsafe(32)
                result = dict(restored=True)
            elif match:
                kind, row_id, suffix = match.group(1), int(match.group(2)), match.group(3)
                if kind == "lots" and suffix and method == "POST":
                    result = inv.move(row_id, data)
                elif kind == "lots" and not suffix and method == "PATCH":
                    result = inv.edit_lot(row_id, data)
                elif kind == "shopping" and not suffix and method == "PATCH":
                    result = inv.edit_shopping(row_id, data)
                elif kind == "shopping" and not suffix and method == "DELETE":
                    inv.delete_shopping(row_id)
                    result = dict(deleted=True)
                else:
                    self.send(405, dict(error="Method not allowed"))
                    return
            else:
                self.send(404, dict(error="Not found"))
                return
            self.send(200, dict(ok=True, result=result))
        except Conflict as exc:
            self.send(409, dict(error=str(exc)))
        except Missing as exc:
            self.send(404, dict(error=str(exc)))
        except Invalid as exc:
            self.send(400, dict(error=str(exc)))
        except sqlite3.OperationalError:
            logging.exception("Database operation failed")
            self.send(503, dict(error="Database is busy or unavailable; no successful write was confirmed"))

    do_POST = do_PATCH = do_DELETE = mutate
