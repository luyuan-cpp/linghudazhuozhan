#!/usr/bin/env python3
"""Build < 4 MiB minigame initial boot bundle + remote CDN bundle manifest for 《灵葫大作战》.

Guarantees WeChat / Douyin / Kuaishou / QQ / Bilibili / Alipay / Quick Games / Discord /
YouTube Playables / Poki / CrazyGames / Telegram Mini Apps first-package compliance while
streaming full heroes, creatures, maps, Spring Festival UI, and audio on demand from CDN.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIENT_ART_DIR = ROOT / "client" / "Assets" / "Art"
STREAMING_DIR = ROOT / "client" / "Assets" / "StreamingAssets"
CDN_DIST_DIR = ROOT / "cdn-dist"

MAX_BOOT_PACKAGE_BYTES = 4 * 1024 * 1024  # 4 MiB minigame hard cap

BOOT_ALLOW_EXACT = {
    "branding/linghu-wordmark-login-1024.png",
    "ui/window-frame.png",
    "ui/paper-card.png",
    "ui/title-plaque.png",
    "ui/primary-normal.png",
    "ui/primary-hover.png",
    "ui/primary-pressed.png",
    "effects/bubbles/bomb-1/00.png",
    "effects/flames/flame10/00.png",
}

BOOT_ALLOW_PREFIXES = (
    "ui/controls/",
    "ui/spring-network-states-v1/",
    "ui/spring-sound-toggle-v1/",
    "ui/spring-room-invitation-flags-v1/",
    "ui/spring-mode-badges-v1/",
    "ui/spring-player-readiness-v1/",
    "runtime/battle-props-20261112/",
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pack_group(rel: str) -> str:
    if rel in BOOT_ALLOW_EXACT or rel.startswith(BOOT_ALLOW_PREFIXES):
        return "core-boot"
    if rel.startswith("audio/"):
        return "remote-audio"
    if rel.startswith("characters/"):
        return "remote-heroes-motion"
    if rel.startswith(("creatures/", "native-final-d48dead2/dew-jade-slime-secondary/")):
        return "remote-creatures-boss"
    if rel.startswith(("maps/", "effects/", "items/", "native-final-d48dead2/")):
        return "remote-maps-effects"
    return "remote-ui-spring"


def main() -> None:
    if not CLIENT_ART_DIR.exists():
        raise SystemExit("Run `python ./tools/sync_art_to_unity.py` first.")

    STREAMING_DIR.mkdir(parents=True, exist_ok=True)
    CDN_DIST_DIR.mkdir(parents=True, exist_ok=True)

    groups: dict[str, list[Path]] = {}
    for p in sorted(CLIENT_ART_DIR.rglob("*")):
        if not p.is_file() or p.name == "art_sync_manifest.json" or p.suffix == ".meta":
            continue
        rel = p.relative_to(CLIENT_ART_DIR).as_posix()
        groups.setdefault(pack_group(rel), []).append(p)

    bundles = []
    boot_bytes = 0
    for grp, files in sorted(groups.items()):
        zip_name = f"{grp}.zip"
        zip_path = CDN_DIST_DIR / zip_name
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for fp in files:
                zf.write(fp, fp.relative_to(CLIENT_ART_DIR).as_posix())
        raw = zip_path.read_bytes()
        sz = len(raw)
        is_boot = grp == "core-boot"
        if is_boot:
            boot_bytes = sz
        bundles.append({
            "name": grp,
            "zip_file": zip_name,
            "bytes": sz,
            "file_count": len(files),
            "sha256": sha256_bytes(raw),
            "is_boot_package": is_boot,
        })

    if boot_bytes <= 0 or boot_bytes > MAX_BOOT_PACKAGE_BYTES:
        raise SystemExit(
            f"BOOT PACKAGE VIOLATION: core-boot.zip is {boot_bytes / 1048576:.3f} MiB (limit 4.000 MiB)"
        )

    manifest = {
        "schema": "linghudazhuozhan.cdn-manifest.v1",
        "boot_bytes": boot_bytes,
        "boot_limit_bytes": MAX_BOOT_PACKAGE_BYTES,
        "bundles": bundles,
    }
    (STREAMING_DIR / "cdn_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"CDN_OK boot={boot_bytes / 1048576:.3f}MiB (<4MiB) bundles={len(bundles)}")
    for b in bundles:
        print(f"  - {b['name']:24s} {b['file_count']:4d} files  {b['bytes'] / 1048576:6.2f} MiB")


if __name__ == "__main__":
    main()
