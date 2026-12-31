"""Exercise the actual Unity city gate over a temporary loopback HTTP server."""
import argparse
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]


def probe(editor, project):
    catalog = ROOT / "cdn-dist/themes/city_pack_catalog.json"
    cities = json.loads(catalog.read_text(encoding="utf-8"))["cities"]
    theme = next(city["theme"] for city in cities if city["startup"])
    entry = next(city for city in cities if city["theme"] == theme and city["city_id"] == "exploration")
    archive = (catalog.parent / entry["url"]).resolve()
    if not archive.is_relative_to(catalog.parent.resolve()):
        raise ValueError("invalid archive URL")
    good = archive.read_bytes()
    if hashlib.sha256(good).hexdigest() != entry["sha256"] or len(good) != entry["bytes"]:
        raise ValueError("rebuild the local archives")
    extra = {}
    for name in ("desert", "pig"):
        item = next(c for c in cities if c["theme"] == theme and c["city_id"] == name)
        path = (catalog.parent / item["url"]).resolve()
        if not path.is_relative_to(catalog.parent.resolve()):
            raise ValueError("invalid city path")
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != item["sha256"]:
            raise ValueError("invalid city package")
        extra["/" + item["url"]] = content
    events = []

    class Fixture(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            path = "/" + entry["url"]
            events.append(self.path)
            if self.path == path:
                data = good
            elif self.path in extra:
                data = extra[self.path]
            elif self.path == "/damaged" + path:
                data = bytes([good[0] ^ 1]) + good[1:]
            elif self.path == "/truncated" + path:
                data = good[:512]
            else:
                self.send_error(404)
                return
            try:
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                for pos in range(0, len(data), 131072):
                    self.wfile.write(data[pos:pos + 131072])
                    time.sleep(.015)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # In-flight cancellation is a test case.

    log = ROOT / ".local/logs/city-probe.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server, tempfile.TemporaryDirectory() as cache:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            env = dict(os.environ, LH_CITY_PROBE=f"http://127.0.0.1:{server.server_port}",
                       LH_CITY_PROBE_CACHE=cache, LH_CITY_CATALOG=str(catalog))
            proc = subprocess.run([str(editor), "-batchmode", "-projectPath", str(project.resolve()),
                                   "-buildTarget", "WebGL", "-executeMethod", "Linghu.Editor.LinghuCityProbe.Run",
                                   "-logFile", str(log)], env=env, timeout=900,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        finally:
            server.shutdown()
            thread.join()
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    for line in lines:
        if line.startswith("CITY_") or "Exception:" in line or "error CS" in line:
            print(line)
    faults = ["/" + f + "/" + entry["url"] for f in ("missing", "truncated", "damaged")]
    if (proc.returncode != 0 or "CITY_PROBE_PASS" not in lines or
            events[-6:] != faults + ["/" + entry["url"], *extra] or len(events) not in (6, 7)):
        raise SystemExit(f"City gate failed. HTTP events {events}, see {log}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--unity", type=Path, default=os.environ.get("UNITY_EDITOR_EXE"))
    parser.add_argument("--project", type=Path, default=ROOT / "client")
    args = parser.parse_args()
    if not args.unity:
        parser.error("supply --unity or set UNITY_EDITOR_EXE")
    probe(args.unity, args.project)
