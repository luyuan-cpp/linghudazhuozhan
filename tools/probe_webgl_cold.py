"""Measure completed WebGL GET bodies on loopback before a player selects a city."""
import argparse
from collections import Counter
import functools
import http.server
import json
from pathlib import Path
import threading
from urllib.parse import urlsplit

from verify_webgl import ROOT, WebHandler, verify

ENTRY = ROOT / "client/Builds/WebGL"
TRACE_DIR = ROOT / ".local/webgl-probes"


class ProbeHandler(WebHandler):
    def copyfile(self, source, outputfile):
        super().copyfile(source, outputfile)
        # Record completed response bodies only. Never log query parameters or headers.
        path = urlsplit(self.path).path
        row = {"path": path, "body": source.tell()}
        with self.server.trace_lock, self.server.trace.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")


def check(rows, audit):
    expected = Counter((entry["file"], entry["bytes"]) for entry in audit["files"])
    actual = Counter((row["path"].removeprefix("/") or "index.html", row["body"]) for row in rows)
    if expected != actual:
        raise ValueError(f"unexpected or repeated bodies: {actual-expected}, missing: {expected-actual}")
    total = sum(row["body"] for row in rows)
    if total > audit["limit_bytes"]:
        raise ValueError("WebGL cold start exceeds 4 MiB")
    return {"response_count": len(rows), "body_bytes": total, "limit_bytes": audit["limit_bytes"],
            "headroom_bytes": audit["limit_bytes"] - total, "responses": rows}


def probe(port, trace):
    handler = functools.partial(ProbeHandler, directory=str(ENTRY), cdn=(ROOT / "cdn-dist/themes").resolve(),
                                full=(ROOT / "client/Builds/WebGLFull").resolve())
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        httpd.trace_lock = threading.Lock()
        httpd.trace = trace
        trace.parent.mkdir(parents=True, exist_ok=True)
        trace.touch(exist_ok=False)
        print(f"Play a main town match at http://127.0.0.1:{port}/ in a fresh browser profile.", flush=True)
        print(f"Before selecting any remote city, run python tools/probe_webgl_cold.py --check {port}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


def main():
    parser = argparse.ArgumentParser()
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--serve", type=int, help="Use a new, unused loopback port for each capture")
    flags.add_argument("--check", type=int, help="Check the recorded traffic for this port")
    args = parser.parse_args()
    port = args.serve if args.serve is not None else args.check
    if not 1 <= port <= 65535:
        parser.error("Use a port in 1..65535")
    trace = TRACE_DIR / f"{port}.jsonl"
    if args.serve:
        probe(port, trace)
        return
    rows = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]
    result = check(rows, verify(ENTRY))
    out = trace.with_suffix(".json")
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("COLD_HTTP_OK", result["response_count"], "bodies", result["body_bytes"], "bytes", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
