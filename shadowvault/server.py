"""ShadowVault ciphertext-only demo backup server (stdlib HTTP server)."""
import argparse, hmac, json, os, re, sqlite3, tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MAGIC = b"SVXOBJ1\n"
ID_RE = re.compile(r"^[a-f0-9]{32}$")
MAX_OBJECT_BYTES = 100 * 1024 * 1024

class VaultHandler(BaseHTTPRequestHandler):
    server_version = "ShadowVaultBackup/1.0"

    def _send(self, code, body=b"", content_type="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _authorized(self):
        expected = self.server.token
        supplied = self.headers.get("Authorization", "")
        supplied = supplied.removeprefix("Bearer ")
        if not expected or not hmac.compare_digest(supplied, expected):
            self._send(401, b'{"error":"unauthorized"}')
            return False
        return True

    def _db(self):
        db = sqlite3.connect(self.server.db_path)
        db.execute("CREATE TABLE IF NOT EXISTS objects (id TEXT PRIMARY KEY, size INTEGER NOT NULL, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        return db

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, b'{"status":"ok"}')
        if not self._authorized(): return
        if self.path == "/objects":
            with self._db() as db:
                rows = db.execute("SELECT id, size, created FROM objects ORDER BY created DESC").fetchall()
            return self._send(200, json.dumps([{"id":r[0],"size":r[1],"created":r[2]} for r in rows]).encode())
        match = re.fullmatch(r"/objects/([a-f0-9]{32})", self.path)
        if not match: return self._send(404, b'{"error":"not found"}')
        oid = match.group(1); path = self.server.object_dir / (oid + ".svxobj")
        if not path.is_file(): return self._send(404, b'{"error":"object not found"}')
        return self._send(200, path.read_bytes(), "application/octet-stream")

    def do_PUT(self):
        if not self._authorized(): return
        match = re.fullmatch(r"/objects/([a-f0-9]{32})", self.path)
        if not match: return self._send(400, b'{"error":"invalid object id"}')
        try: length = int(self.headers.get("Content-Length", "-1"))
        except ValueError: length = -1
        if length < len(MAGIC) + 28 or length > MAX_OBJECT_BYTES:
            return self._send(413, b'{"error":"invalid object size (maximum 100 MiB)"}')
        data = self.rfile.read(length)
        if len(data) != length or not data.startswith(MAGIC):
            return self._send(400, b'{"error":"invalid encrypted object"}')
        oid = match.group(1); target = self.server.object_dir / (oid + ".svxobj")
        fd, temp_name = tempfile.mkstemp(prefix="upload-", dir=self.server.object_dir)
        try:
            with os.fdopen(fd, "wb") as f: f.write(data)
            os.replace(temp_name, target)
            with self._db() as db:
                db.execute("INSERT OR REPLACE INTO objects(id,size) VALUES (?,?)", (oid, len(data)))
        finally:
            if os.path.exists(temp_name): os.unlink(temp_name)
        return self._send(201, json.dumps({"stored":True,"id":oid,"bytes":len(data)}).encode())

    def log_message(self, fmt, *args):
        print("[server] " + fmt % args)


def main():
    p = argparse.ArgumentParser(description="ShadowVault encrypted backup server")
    p.add_argument("--host", default="127.0.0.1", help="Use 127.0.0.1 for local testing")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--data", default=str(Path.home() / ".shadowvault-server"))
    args = p.parse_args()
    token = os.environ.get("SHADOWVAULT_SERVER_TOKEN", "")
    if len(token) < 24:
        p.error("Set SHADOWVAULT_SERVER_TOKEN to a random value of at least 24 characters")
    data_dir = Path(args.data).expanduser(); object_dir = data_dir / "objects"
    object_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(data_dir, 0o700); os.chmod(object_dir, 0o700)
    httpd = ThreadingHTTPServer((args.host, args.port), VaultHandler)
    httpd.token = token; httpd.object_dir = object_dir; httpd.db_path = data_dir / "metadata.sqlite3"
    print(f"ShadowVault backup server listening on http://{args.host}:{args.port}")
    print(f"Storage directory: {data_dir}")
    print("Press Ctrl+C to stop. For remote use, put this behind HTTPS; do not expose plain HTTP to the internet.")
    try: httpd.serve_forever()
    except KeyboardInterrupt: print("\nStopping server...")
    finally: httpd.server_close()

if __name__ == "__main__": main()
