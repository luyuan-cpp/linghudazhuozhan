"""Verify the exact optional Unity feature archives. Optionally audit a full-only browser trace."""
import argparse
from collections import Counter
import hashlib
import json
import zipfile

from build_full import ART, DIST, LABELS, MAX_PACK, ROOT, group
from probe_webgl_cold import TRACE_DIR
from verify_webgl import verify


def check_features(dest=DIST, source=ART):
    plan = json.loads((dest / "web_features.json").read_bytes())
    local = plan["local"]
    if len(set(local)) != len(local) or any(group(k) != "local" or not (source / k).is_file() for k in local):
        raise ValueError("Invalid local lobby art")
    seen = set(local)
    packages = {}
    for part in plan["features"]:
        p, keys = part["package"], part["keys"]
        name, sha = p["city_id"], p["sha256"]
        if name not in LABELS or name in packages or p["pack"] != "pack_dao_q_feature_" + name:
            raise ValueError("Unexpected feature")
        if p["url"] != sha + "/" + p["pack"] + ".zip" or not 0 < p["bytes"] <= MAX_PACK:
            raise ValueError("Invalid feature metadata")
        archive = dest / p["url"]
        if archive.stat().st_size != p["bytes"] or hashlib.sha256(archive.read_bytes()).hexdigest() != sha:
            raise ValueError("Feature digest or size mismatch")
        with zipfile.ZipFile(archive) as z:
            if z.namelist() != keys or not keys or len(keys) != p["file_count"]:
                raise ValueError("Feature index mismatch")
            for key in keys:
                if key in seen or group(key) != name or z.read(key) != (source / key).read_bytes():
                    raise ValueError("Invalid feature content " + key)
                seen.add(key)
        packages[name] = p
    if set(packages) != set(LABELS) or seen != {k for f in source.rglob("*.png")
                                               if group(k := f.relative_to(source).as_posix())}:
        raise ValueError("Incomplete lobby or feature set")
    return packages


def check_trace(rows, full, packages, exploration):
    # Start at /full/ on a fresh origin. Play classic, then expedition, then reload and replay classic.
    visits = [i for i, r in enumerate(rows) if r["path"] == "/full/"]
    if len(visits) != 2 or visits[0] != 0:
        raise ValueError("Expected one cold lobby and one reload")
    first, replay = rows[:visits[1]], rows[visits[1]:]
    cut = next((i for i, r in enumerate(first) if r["path"].startswith("/cdn/")), len(first))
    cold = first[:cut]
    paths = {"/full/" + ("" if f["file"] == "index.html" else f["file"]): f["bytes"] for f in full["files"]}
    for stage in (cold, replay):
        if any(paths.get(r["path"]) != r["body"] for r in stage):
            raise ValueError("Unexpected download in lobby or replay")
    if any(Counter(r["path"] for r in cold)[path] != 1 for path in paths if path.startswith("/full/Build/")):
        raise ValueError("Missing or duplicate cold player file")
    classic = [packages[k] for k in ("board", "heroes", "effects", "results", "crest")]
    extra = [exploration, packages["monsters"]]
    if first[cut:] != [dict(path="/cdn/themes/" + p["url"], body=p["bytes"]) for p in classic + extra]:
        raise ValueError("Unexpected archive set or order")
    return dict(lobby_body_bytes=sum(r["body"] for r in cold), classic_bytes=sum(p["bytes"] for p in classic),
                expedition_extra_bytes=sum(p["bytes"] for p in extra), replay_zip_bytes=0,
                cold=cold, downloads=first[cut:], reload=replay)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--trace", type=int, help="Port used by probe_webgl_cold.py --serve")
    args = cli.parse_args()
    info = check_features()
    print("FEATURES_OK", {k: v["bytes"] for k, v in info.items()})
    if args.trace:
        full = verify(ROOT / "client/Builds/WebGLFull")
        trace = TRACE_DIR / f"{args.trace}.jsonl"
        cities = json.loads((DIST / "city_pack_catalog.json").read_bytes())["cities"]
        result = check_trace([json.loads(line) for line in trace.read_text("utf8").splitlines()], full,
                             info, next(c for c in cities if c["city_id"] == "exploration"))
        out = trace.with_suffix(".full.json")
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
        print("FULL_TRACE_OK", result["lobby_body_bytes"], out.relative_to(ROOT))
