"""Check the actual Unity WebGL distribution and local HTTP responses."""
import argparse
import functools
import hashlib
import http.server
import json
import re
import tempfile
from pathlib import Path
import threading
import urllib.request
import shutil

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 4 * 1024 * 1024


class WebHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, cdn, full=None, **kwargs):
        self.cdn = cdn
        self.full = full
        super().__init__(*args, **kwargs)

    def send_head(self):
        path = urllib.parse.urlsplit(self.path).path
        if self.full is not None and path.startswith("/full/"):
            rel = urllib.parse.unquote(path[6:]) or "index.html"
            file = (self.full / rel).resolve()
            if not file.is_relative_to(self.full) or not file.is_file():
                self.send_error(404)
                return None
            return self.serve_file(file)
        if not path.startswith("/cdn/themes/"):
            return super().send_head()
        # Serve only published city archives and catalogs, never list or traverse the CDN.
        rel = path[len("/cdn/themes/"):]
        if (rel not in ("city_pack_catalog.json", "theme_catalog.json") and not
                re.fullmatch(r"[0-9a-f]{64}/pack_[a-z0-9_]+_(?:city|feature)_[a-z0-9_]+\.zip", rel)):
            self.send_error(404)
            return None
        file = (self.cdn / rel).resolve()
        if not file.is_relative_to(self.cdn) or not file.is_file():
            self.send_error(404)
            return None
        return self.serve_file(file)

    def serve_file(self, file):
        stat = file.stat()
        # Revalidate large player assets on reload without transferring an unchanged WASM/data body.
        # Keep the HTML entry uncached so a new release is always discovered.
        etag = None if file.suffix == ".html" else f'W/"{stat.st_mtime_ns:x}-{stat.st_size:x}"'
        if etag and self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.end_headers()
            return None
        stream = file.open("rb")
        self.send_response(200)
        if etag:
            self.send_header("ETag", etag)
        self.send_header("Content-Type", self.guess_type(str(file)))
        self.send_header("Content-Length", str(stat.st_size))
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


class PreviewServer(http.server.ThreadingHTTPServer):
    # Several isolated clients may request assets at the same instant.
    request_queue_size = 64


def server(folder, port=0, cdn=ROOT / 'cdn-dist/themes', full=None):
    return PreviewServer(("127.0.0.1", port),
            functools.partial(WebHandler, directory=str(folder), cdn=cdn.resolve(),
                              full=full.resolve() if full else None))


def verify(folder):
    files = sorted(f for f in folder.rglob("*") if f.is_file())
    index = (folder / "index.html").read_text(encoding="utf-8")
    for suffix in (".loader.js", ".framework.js", ".wasm", ".data"):
        candidates = [f for f in files if f.parent == folder / "Build"
                      and f.name.removesuffix(".br").removesuffix(".gz").endswith(suffix)]
        if len(candidates) != 1 or candidates[0].name not in index:
            raise ValueError(f"missing, stale or ambiguous build file: {suffix}")
    if (folder / "town.json").exists():
        manifest = json.loads((folder / "town.json").read_text(encoding="utf-8"))
        # Old verified installations still reference WOFF while publish() archives them.
        font = "town.woff" if "town.woff" in index and "town.woff2" not in index else "town.woff2"
        required = {font, "town.js", "view.js", "online.js", "cities.js",
                    *manifest["art"].values(), *manifest["sounds"].values()}
        included = {f.relative_to(folder).as_posix() for f in files}
        if not required <= included or any(f.endswith(".zip") for f in included):
            raise ValueError("Incomplete town or remote city included in initial package")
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


def publish(folder, full=False):
    audit = verify(folder)
    label = "full_" if full else ""
    out = ROOT / f".local/webgl_{label}report.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"WEBGL_HTTP_OK files={len(audit['files'])} bytes={audit['distribution_bytes']} full={full}")
    if full and audit["distribution_bytes"] > 24 * 1024 ** 2:
        raise ValueError("WEBGL_FULL_OVER_BUDGET: optional Unity lobby exceeds 24 MiB")
    if not full and not audit["under_limit"]:
        raise ValueError("WEBGL_OVER_BUDGET: initial package exceeds 4 MiB")
    dest = ROOT / "client/Builds" / ("WebGLFull" if full else "WebGL")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != dest or dest.is_symlink() or not dest.resolve().is_relative_to(ROOT):
        raise ValueError("Unexpected build destination")
    if dest.exists():
        # Only replace recognized outputs. Preserve the previous build when its file set changes.
        known = {x["file"] for x in audit["files"]}
        old = {f.relative_to(dest).as_posix() for f in dest.rglob("*") if f.is_file()}
        if any(f.is_symlink() or not f.resolve().is_relative_to(dest) for f in dest.rglob("*")):
            raise ValueError("Build includes a link outside the output")
        if old - known:
            if not (dest / "index.html").is_file() or not (dest / "Build").is_dir():
                raise ValueError("Destination is not an existing Unity build")
            verify(dest)
            archive = Path(tempfile.mkdtemp(prefix="previous-webgl-", dir=out.parent)).resolve()
            if not archive.is_relative_to(ROOT / ".local"):
                raise ValueError("Unexpected archive path")
            dest.rename(archive / dest.name)
            print("Previous build preserved in", archive.relative_to(ROOT))
    shutil.copytree(folder, dest, dirs_exist_ok=True)
    if verify(dest) != audit:
        raise ValueError("local build copy mismatch")
    return audit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "client/Builds/WebGL")
    parser.add_argument("--publish-local", action="store_true")
    parser.add_argument("--serve", type=int, metavar="PORT")
    parser.add_argument("--publish-full", action="store_true", help="Stage the optional full client separately")
    parser.add_argument("--full-source", type=Path, default=ROOT / "client/Builds/WebGLFull")
    args = parser.parse_args()
    if args.serve:
        with server(args.source, args.serve, full=args.full_source) as httpd:
            print(f"Local WebGL: http://127.0.0.1:{httpd.server_port}/", flush=True)
            httpd.serve_forever()
        return
    if args.publish_local or args.publish_full:
        if args.publish_local and args.publish_full:
            parser.error("Choose one output")
        publish(args.source, full=args.publish_full)
        return
    audit = verify(args.source)
    out = ROOT / ".local/webgl_report.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"WEBGL_HTTP_OK files={len(audit['files'])} bytes={audit['distribution_bytes']}")
    if not audit["under_limit"]:
        raise SystemExit("WEBGL_OVER_BUDGET: actual distribution exceeds 4 MiB")


if __name__ == "__main__":
    main()
