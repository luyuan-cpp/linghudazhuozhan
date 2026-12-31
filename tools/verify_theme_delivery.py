"""Check staged CDN packages over loopback. No Unity or scene transition is simulated."""
import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
import tempfile
import threading
import urllib.request
import zipfile

from verify_webgl import ROOT, server


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(folder):
    fetched = []
    with server(folder) as host, tempfile.TemporaryDirectory() as tmp:
        thread = threading.Thread(target=host.serve_forever, daemon=True)
        thread.start()
        origin = f"http://127.0.0.1:{host.server_port}/"

        def read_catalog(name):
            with urllib.request.urlopen(origin + name, timeout=10) as response:
                data = json.load(response)
                require(data["schema"] == 1, "unsupported catalog format")
                return data

        def check(entry):
            name, sha = entry["pack"], entry["sha256"]
            require(re.fullmatch(r"pack_[a-z0-9_]+", name) and re.fullmatch(r"[a-f0-9]{64}",sha),
                    "invalid pack identity")
            require(entry["url"] == f"{sha}/{name}.zip", "unexpected catalog route")
            dest = Path(tmp) / sha
            if dest.is_file():
                with dest.open("rb") as f:
                    if dest.stat().st_size == entry["bytes"] and hashlib.file_digest(f,"sha256").hexdigest() == sha:
                        return "cached"
            pending = dest.with_suffix(".partial")
            fetched.append(name)
            with urllib.request.urlopen(origin + entry["url"], timeout=30) as response:
                with pending.open("wb") as out:
                    while chunk := response.read(65536):
                        out.write(chunk)
                        require(out.tell() <= entry["bytes"], "oversized pack")
            with pending.open("rb") as f:
                require(pending.stat().st_size == entry["bytes"], "incomplete pack")
                require(hashlib.file_digest(f,"sha256").hexdigest() == sha, "digest mismatch")
            with zipfile.ZipFile(pending) as archive:
                names = archive.namelist()
                require(len(names)==len(set(names))==entry["file_count"], "bad archive entry count")
                require(all(not PurePosixPath(n).is_absolute() and ".." not in PurePosixPath(n).parts
                            and ":" not in n and "\\" not in n for n in names), "unsafe archive name")
                require(archive.testzip() is None, "bad CRC")
            pending.replace(dest)
            return "downloaded"

        try:
            themes = read_catalog("theme_catalog.json")
            cities = read_catalog("city_pack_catalog.json")["cities"]
            selected = themes["default_theme"]
            startup = [c for c in cities if c["startup"]]
            require(len(startup)==1 and startup[0]["theme"]==selected and startup[0]["city_id"]=="main",
                    "exactly one default main city must be selected")
            main = startup[0]
            check(main)
            require(fetched == [main["pack"]], "unexpected initial request")
            print("STARTUP", fetched[0], main["bytes"])
            versions = {e["theme"]: e["version"] for e in themes["themes"]}
            for city in cities:
                require(city["version"] == versions[city["theme"]], "stale city catalog")
                if not city["startup"]:
                    require(check(city)=="downloaded", "unexpected shared city payload")
                require(check(city)=="cached", "unexpected cache miss")
            for theme in themes["themes"]:
                check(theme)
            before = len(fetched)
            (Path(tmp) / main["sha256"]).write_bytes(b"bad-cache")
            require(check(main)=="downloaded" and len(fetched)==before+1, "failed corrupt cache recovery")
            print("PACK_HTTP_OK", "cities", len(cities), "themes", len(versions),
                  "requests", len(fetched), "corruption_recovered", True)
        finally:
            host.shutdown()
            thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path,default=ROOT / "cdn-dist/themes")
    audit(parser.parse_args().source)
