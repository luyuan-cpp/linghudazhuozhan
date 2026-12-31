"""Check the actual Unity WebGL distribution and local HTTP responses."""
import argparse
import functools
import hashlib
import http.server
import json
import re
from pathlib import Path
import threading
import urllib.request
import shutil

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 4 * 1024 * 1024


class WebHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, cdn, **kwargs):
        self.cdn = cdn
        super().__init__(*args, **kwargs)

    def send_head(self):
        path = urllib.parse.urlsplit(self.path).path
        if not path.startswith("/cdn/themes/"):
            return super().send_head()
        # Serve only published city archives and catalogs, never list or traverse the CDN.
        rel = path[len("/cdn/themes/"):]
        if (rel not in ("city_pack_catalog.json", "theme_catalog.json") and not
                re.fullmatch(r"[0-9a-f]{64}/pack_[a-z0-9_]+_city_[a-z0-9_]+\.zip", rel)):
            self.send_error(404)
            return None
        file = (self.cdn / rel).resolve()
        if not file.is_relative_to(self.cdn) or not file.is_file():
            self.send_error(404)
            return None
        stream = file.open("rb")
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(str(file)))
        self.send_header("Content-Length", str(file.stat().st_size))
        self.end_headers()
        return stream

    def log_message(self, *args):
        pass

    def end_headers(self):
        if self.path.endswith(".br"):
            self.send_header("Content-Encoding", "br")
        elif self.path.endswith(".gz"):
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def guess_type(self, path):
        path = path.removesuffix(".br").removesuffix(".gz")
        if path.endswith(".wasm"):
            return "application/wasm"
        if path.endswith(".js"):
            return "application/javascript"
        return super().guess_type(path)


def server(folder, port=0, cdn=ROOT / 'cdn-dist/themes'):
    return http.server.ThreadingHTTPServer(("127.0.0.1", port),
            functools.partial(WebHandler, directory=str(folder), cdn=cdn.resolve()))


def verify(folder):
    files = sorted(f for f in folder.rglob("*") if f.is_file())
    index = (folder / "index.html").read_text(encoding="utf-8")
    for suffix in (".loader.js", ".framework.js", ".wasm", ".data"):
        candidates = [f for f in files if f.parent == folder / "Build"
                      and f.name.removesuffix(".br").removesuffix(".gz").endswith(suffix)]
        if len(candidates) != 1 or candidates[0].name not in index:
            raise ValueError(f"missing, stale or ambiguous build file: {suffix}")
    report = []
    with server(folder) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            for path in files:
                rel = path.relative_to(folder).as_posix()
                url = f"http://127.0.0.1:{httpd.server_port}/{urllib.parse.quote(rel)}"
                with urllib.request.urlopen(url, timeout=30) as r, path.open("rb") as f:
                    sha = hashlib.file_digest(f, "sha256").hexdigest()
                    if r.status != 200 or hashlib.file_digest(r, "sha256").hexdigest() != sha:
                        raise ValueError(f"bad local response: {rel}")
                    if path.stat().st_size == 0:
                        raise ValueError(f"empty: {rel}")
                    report.append(dict(file=rel, bytes=path.stat().st_size, sha256=sha))
        finally:
            httpd.shutdown()
            thread.join()
    total = sum(f["bytes"] for f in report)
    return dict(files=report, distribution_bytes=total, limit_bytes=LIMIT, under_limit=total<=LIMIT)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "client/Builds/WebGL")
    parser.add_argument("--publish-local", action="store_true")
    parser.add_argument("--serve", type=int, metavar="PORT")
    args = parser.parse_args()
    if args.serve:
        with server(args.source, args.serve) as httpd:
            print(f"Local WebGL: http://127.0.0.1:{httpd.server_port}/", flush=True)
            httpd.serve_forever()
        return
    audit = verify(args.source)
    if args.publish_local:
        dest = ROOT / "client/Builds/WebGL"
        if dest.exists():
            known = {x["file"] for x in audit["files"]}
            if any(f.relative_to(dest).as_posix() not in known for f in dest.rglob("*") if f.is_file()):
                raise ValueError("unexpected files under client/Builds/WebGL, refusing to overwrite")
        shutil.copytree(args.source, dest, dirs_exist_ok=True)
        if verify(dest) != audit:
            raise ValueError("local build copy mismatch")
    out = ROOT / ".local/webgl_report.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"WEBGL_HTTP_OK files={len(audit['files'])} bytes={audit['distribution_bytes']}")
    if not audit["under_limit"]:
        raise SystemExit("WEBGL_OVER_BUDGET: actual distribution exceeds 4 MiB")


if __name__ == "__main__":
    main()
