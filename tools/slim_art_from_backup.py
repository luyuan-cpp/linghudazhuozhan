#!/usr/bin/env python3
"""Extract Git-LFS slimmed official runtime art for 《灵葫大作战》 from the backup art repo.

Usage:
  python ./tools/slim_art_from_backup.py --source <path-to-qqtang-daoist-remake-or-art-backup>

Design goals:
  - Keep 100% of formal runtime sprites, animations, Spring UI controls, audio, and provenance receipts.
  - Strip multi-GB raw uncropped work sheets, intermediate native .img packs, and scratch dumps.
  - Include all 8 final-delivery native paths / 49 frames from commit d48dead2 (露玉水团副层 + 4 触发 + 2 备用破坏).
  - Emit deterministic SHA-256 manifest (ART_SLIMMING_MANIFEST.json) and nine_slice_borders.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ART_DIR = ROOT / "art"
RUNTIME_DIR = ART_DIR / "runtime"

SOURCE_BACKUP_REPO = "luyuan-cpp/qqtang-daoist-art-backup"
SOURCE_BACKUP_COMMIT = "d48dead250316a4634682859f579f304601e0596"

# Resize caps for oversized raw Spring v6 hero masters so HD clarity is preserved without multi-MB bloat.
SPRING_V6_MAX_DIM: Dict[str, Tuple[int, int]] = {
    "login_bg_spring.png": (1280, 854),
    "lobby_room_bg_spring.png": (1280, 854),
    "logo_spring.png": (1024, 683),
    "window_frame_spring.png": (1024, 683),
    "hud_bar_spring.png": (1024, 683),
    "primary_btn_spring.png": (768, 512),
    "seat_card_spring.png": (512, 512),
    "portrait_role_1_spring.png": (512, 512),
    "portrait_role_2_spring.png": (512, 512),
    "portrait_role_3_spring.png": (512, 512),
    "portrait_role_4_spring.png": (512, 512),
}

# Explicit 9-slice border ratios [left, bottom, right, top] in pixel-proportional fractions for Unity Sprite.border.
NINE_SLICE_SPECS: Dict[str, Tuple[float, float, float, float]] = {
    "ui/window-frame.png": (0.18, 0.18, 0.18, 0.18),
    "ui/paper-card.png": (0.16, 0.16, 0.16, 0.16),
    "ui/title-plaque.png": (0.18, 0.22, 0.18, 0.22),
    "ui/primary-normal.png": (0.20, 0.24, 0.20, 0.24),
    "ui/primary-hover.png": (0.20, 0.24, 0.20, 0.24),
    "ui/primary-pressed.png": (0.20, 0.24, 0.20, 0.24),
    "ui/controls/secondary-normal.png": (0.18, 0.24, 0.18, 0.24),
    "ui/controls/secondary-hover.png": (0.18, 0.24, 0.18, 0.24),
    "ui/controls/tab-normal.png": (0.18, 0.24, 0.18, 0.24),
    "ui/controls/tab-active.png": (0.18, 0.24, 0.18, 0.24),
    "ui/controls/input-normal.png": (0.16, 0.22, 0.16, 0.22),
    "ui/controls/scroll-track.png": (0.25, 0.14, 0.25, 0.14),
    "ui/controls/scroll-thumb.png": (0.25, 0.18, 0.25, 0.18),
    "ui/spring-festival-v6/window_frame_spring.png": (0.16, 0.16, 0.16, 0.16),
    "ui/spring-festival-v6/hud_bar_spring.png": (0.14, 0.22, 0.14, 0.22),
    "ui/spring-festival-v6/primary_btn_spring.png": (0.18, 0.24, 0.18, 0.24),
    "ui/spring-festival-v6/seat_card_spring.png": (0.16, 0.16, 0.16, 0.16),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_exact(src: Path, dst: Path) -> dict:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return {
        "rel": dst.relative_to(RUNTIME_DIR).as_posix(),
        "bytes": dst.stat().st_size,
        "sha256": sha256_file(dst),
        "mode": "lossless_exact",
    }


def copy_optimized_png(src: Path, dst: Path, max_size: Tuple[int, int]) -> dict:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        rgba = im.convert("RGBA")
        orig_size = rgba.size
        if rgba.width > max_size[0] or rgba.height > max_size[1]:
            rgba.thumbnail(max_size, Image.Resampling.LANCZOS)
        rgba.save(dst, format="PNG", optimize=True)
    return {
        "rel": dst.relative_to(RUNTIME_DIR).as_posix(),
        "bytes": dst.stat().st_size,
        "sha256": sha256_file(dst),
        "mode": f"hd_downscaled_{orig_size[0]}x{orig_size[1]}_to_{rgba.size[0]}x{rgba.size[1]}",
    }


def dir_total_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def collect_d48dead2_final_wave(src_assets: Path, records: List[dict]) -> dict:
    """Extract all 8 newly delivered native paths / 49 runtime frames + provenance receipts."""
    counts = {
        "dew_jade_slime_secondary_frames": 0,
        "map_trigger_17021_frames": 0,
        "map_trigger_variants_frames": 0,
        "map_optional_die_frames": 0,
    }
    base_out = RUNTIME_DIR / "native-final-d48dead2"

    # 1) Dew Jade Slime secondary layer (2 native paths: stand 4f + walk 24f = 28 frames)
    slime_src = src_assets / "creatures" / "spring-native-dew-jade-slime-role33-secondary-v1"
    slime_out = base_out / "dew-jade-slime-secondary"
    for sub in ("stand", "walk"):
        for f in sorted((slime_src / "frames" / sub).glob("*.png")):
            records.append(copy_exact(f, slime_out / "frames" / sub / f.name))
            counts["dew_jade_slime_secondary_frames"] += 1
    for meta in ("native-contact.png", "manifest.json", "source-registration.json", "fixture-receipt.json"):
        p = slime_src / meta
        if p.exists():
            records.append(copy_exact(p, slime_out / meta))

    # 2) Map trigger 17021 stone gate (1 native path, 4 frames)
    gate_src = src_assets / "maps" / "spring-native-placed-trigger-art-v1"
    gate_out = base_out / "map-trigger-17021"
    for f in sorted(gate_src.glob("trigger-*.png")):
        records.append(copy_exact(f, gate_out / f.name))
        counts["map_trigger_17021_frames"] += 1
    for meta in ("native-contact.png", "manifest.json", "art-evidence.json", "source-contract.json", "fixture-receipt.json"):
        p = gate_src / meta
        if p.exists():
            records.append(copy_exact(p, gate_out / meta))

    # 3) Map trigger variants 5021/5034/19032 (3 native paths, 4+3+3 = 10 frames)
    var_src = src_assets / "maps" / "spring-native-placed-object-trigger-variants-v1"
    var_out = base_out / "map-trigger-variants"
    for elem_id in ("5021", "5034", "19032"):
        for f in sorted((var_src / elem_id).glob("trigger-*.png")):
            records.append(copy_exact(f, var_out / elem_id / f.name))
            counts["map_trigger_variants_frames"] += 1
        for meta in ("native-contact.png", "manifest.json", "art-evidence.json"):
            p = var_src / elem_id / meta
            if p.exists():
                records.append(copy_exact(p, var_out / elem_id / meta))
        receipt = var_src / elem_id / "fixed-trigger-overlay-v1" / "fixture-receipt.json"
        if receipt.exists():
            records.append(copy_exact(receipt, var_out / elem_id / "fixture-receipt.json"))
    for gen in sorted(var_src.glob("*.generation.json")):
        records.append(copy_exact(gen, var_out / gen.name))

    # 4) Map optional die 6008 & 5026 (2 native paths, 3+4 = 7 frames)
    die_src = src_assets / "maps" / "spring-native-nonpositive-die-art-v1"
    die_out = base_out / "map-optional-die"
    for elem_id in ("6008", "5026"):
        for f in sorted((die_src / elem_id).glob("die-*.png")):
            records.append(copy_exact(f, die_out / elem_id / f.name))
            counts["map_optional_die_frames"] += 1
        gen = die_src / elem_id / "break-master.png.generation.json"
        if gen.exists():
            records.append(copy_exact(gen, die_out / elem_id / gen.name))
    for meta in ("native-contact.png", "manifest.json", "render-evidence.json", "source-contract.json", "fixture-receipt.json"):
        p = die_src / meta
        if p.exists():
            records.append(copy_exact(p, die_out / meta))

    counts["total_d48dead2_frames"] = sum(counts.values())
    if counts["total_d48dead2_frames"] != 49:
        raise RuntimeError(f"Expected 49 final-wave frames, got {counts}")
    return counts


def build_nine_slice_borders() -> dict:
    borders: Dict[str, dict] = {}
    for rel, (fl, fb, fr, ft) in sorted(NINE_SLICE_SPECS.items()):
        p = RUNTIME_DIR / rel
        if not p.exists():
            continue
        with Image.open(p) as im:
            w, h = im.size
        l = max(8, round(w * fl))
        b = max(8, round(h * fb))
        r = max(8, round(w * fr))
        t = max(8, round(h * ft))
        # Ensure borders never overlap on small sprites.
        if l + r >= w - 4:
            l = r = max(4, (w - 4) // 2)
        if b + t >= h - 4:
            b = t = max(4, (h - 4) // 2)
        borders[rel] = {"width": w, "height": h, "border": [l, b, r, t]}

    out = RUNTIME_DIR / "ui" / "controls" / "nine_slice_borders.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps({"schema": "linghudazhuozhan.nine-slice.v1", "items": borders}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return borders


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=Path(os.environ.get("LH_ART_BACKUP_DIR", "")),
        help="Path to local qqtang-daoist-remake / qqtang-daoist-art-backup checkout",
    )
    args = parser.parse_args()
    source: Path = args.source
    if not str(source) or not source.exists():
        raise SystemExit("Pass --source <path-to-art-backup> or set LH_ART_BACKUP_DIR.")

    dist_assets = source / "dist-independent" / "assets"
    raw_assets = source / "assets"
    if not dist_assets.exists() or not raw_assets.exists():
        raise SystemExit(f"Source directory missing dist-independent/assets or assets: {source}")

    if RUNTIME_DIR.exists():
        shutil.rmtree(RUNTIME_DIR)
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

    records: List[dict] = []
    seen_rel: set[str] = set()

    def add_record(rec: dict) -> None:
        if rec["rel"] not in seen_rel:
            seen_rel.add(rec["rel"])
            records.append(rec)

    # 1. All 670 curated independent-version runtime assets (lossless exact copy)
    for src in sorted(dist_assets.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(dist_assets)
        add_record(copy_exact(src, RUNTIME_DIR / rel))

    # 2. Spring Festival v6 hero UI sprites (HD downscaled cleanly + exact .generation.json receipts)
    v6_dir = raw_assets / "ui" / "spring-festival-v6"
    if v6_dir.exists():
        for src in sorted(v6_dir.iterdir()):
            if not src.is_file():
                continue
            dst = RUNTIME_DIR / "ui" / "spring-festival-v6" / src.name
            if src.name in SPRING_V6_MAX_DIM:
                add_record(copy_optimized_png(src, dst, SPRING_V6_MAX_DIM[src.name]))
            elif src.suffix.lower() == ".json":
                add_record(copy_exact(src, dst))

    # 3. Full multi-frame battle effects & pure-cosmetic Spring bubble skins (1189 & 1445)
    for rel_dir in (
        "effects/bubbles/bomb-1",
        "effects/bubbles/bomb-4",
        "effects/bubbles/skins/1189",
        "effects/bubbles/skins/1445",
        "effects/flames/flame10",
        "effects/states/protection-bubble",
        "effects/states/cloudburst-explosion",
        "effects/states/rescue-lower-cloud-arc",
        "effects/states/rescue-upper-cloud-arc",
    ):
        d = raw_assets / rel_dir
        if not d.exists():
            continue
        for src in sorted(d.iterdir()):
            if not src.is_file():
                continue
            if "master" in src.name.lower() or src.suffix.lower() not in (".png", ".json"):
                continue
            dst = RUNTIME_DIR / rel_dir / src.name
            if not dst.exists():
                add_record(copy_exact(src, dst))

    # 4. All 8 final-wave d48dead2 native paths / 49 runtime frames + receipts
    d48_counts = collect_d48dead2_final_wave(raw_assets, records)

    # 5. Generate exact 9-slice UI border table
    borders = build_nine_slice_borders()
    ns_path = RUNTIME_DIR / "ui" / "controls" / "nine_slice_borders.json"
    add_record({
        "rel": ns_path.relative_to(RUNTIME_DIR).as_posix(),
        "bytes": ns_path.stat().st_size,
        "sha256": sha256_file(ns_path),
        "mode": "generated_metadata",
    })

    # Copy top-level handoff ledger doc for auditability
    handoff = source / "docs" / "SPRING_ART_HANDOFF_20261206.md"
    if handoff.exists():
        shutil.copy2(handoff, ART_DIR / "SPRING_ART_HANDOFF_20261206.md")

    raw_bytes = dir_total_bytes(raw_assets)
    slim_bytes = dir_total_bytes(RUNTIME_DIR)
    savings_pct = (1.0 - (slim_bytes / raw_bytes)) * 100.0 if raw_bytes > 0 else 0.0

    # Deduplicate records by rel path keeping latest
    unique_records = list({r["rel"]: r for r in records}.values())
    unique_records.sort(key=lambda r: r["rel"])

    manifest = {
        "schema": "linghudazhuozhan.art-slimming-manifest.v1",
        "source_backup_repo": SOURCE_BACKUP_REPO,
        "source_backup_commit": SOURCE_BACKUP_COMMIT,
        "raw_assets_bytes": raw_bytes,
        "slim_runtime_bytes": slim_bytes,
        "savings_percent": round(savings_pct, 2),
        "total_runtime_files": len(unique_records),
        "nine_slice_controls": len(borders),
        "final_wave_d48dead2": d48_counts,
        "files": unique_records,
    }
    (ART_DIR / "ART_SLIMMING_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"SLIM_OK files={len(unique_records)} "
        f"raw={raw_bytes / 1048576:.2f}MiB -> slim={slim_bytes / 1048576:.2f}MiB "
        f"(saved {savings_pct:.2f}%) nine_slice={len(borders)} d48dead2_frames={d48_counts['total_d48dead2_frames']}"
    )


if __name__ == "__main__":
    main()
