#!/usr/bin/env python3
"""Sync slimmed runtime art from art/runtime/ into gitignored client/Assets/Art/."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "art" / "runtime"
DST_DIR = ROOT / "client" / "Assets" / "Art"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    if not SRC_DIR.exists():
        raise SystemExit(
            "Missing art/runtime/. Run `git submodule update --init --recursive` or `python ./tools/slim_art_from_backup.py --source <dir>` first."
        )

    DST_DIR.mkdir(parents=True, exist_ok=True)
    # Remove stale files inside DST_DIR except Unity .meta files so GUIDs remain stable when present.
    src_rels = {p.relative_to(SRC_DIR).as_posix() for p in SRC_DIR.rglob("*") if p.is_file()}
    for old in sorted(DST_DIR.rglob("*"), reverse=True):
        if old.is_file() and old.suffix != ".meta" and old.name != "art_sync_manifest.json":
            rel = old.relative_to(DST_DIR).as_posix()
            if rel not in src_rels:
                old.unlink()

    synced = []
    total_bytes = 0
    for src in sorted(SRC_DIR.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(SRC_DIR)
        dst = DST_DIR / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        sz = dst.stat().st_size
        total_bytes += sz
        synced.append({
            "rel": rel.as_posix(),
            "bytes": sz,
            "sha256": sha256_file(dst),
        })

    manifest = {
        "schema": "linghudazhuozhan.art-sync-manifest.v1",
        "file_count": len(synced),
        "total_bytes": total_bytes,
        "files": synced,
    }
    (DST_DIR / "art_sync_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"SYNC_OK files={len(synced)} size={total_bytes / 1048576:.2f}MiB -> client/Assets/Art/")


if __name__ == "__main__":
    main()
