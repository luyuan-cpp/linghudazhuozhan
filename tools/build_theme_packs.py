"""Deterministic CDN staging. Build from approved runtime exports only."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
import zipfile

from build_cdn_bundles import pack_group, MAX_BOOT_PACKAGE_BYTES

ROOT = Path(__file__).resolve().parents[1]
THEMES = ("dao_q", "coc_cartoon", "native")
DIRECTIONS = ("landscape", "portrait")


def write_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    temp.replace(path)


def pack(out, name, source, files):
    if not files:
        raise ValueError(f"empty pack: {name}")
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        path = Path(tmp) / (name + ".zip")
        with zipfile.ZipFile(path, "w") as z:
            for f in sorted(files):
                raw = f.read_bytes()
                if not raw or raw.startswith(b"version https://git-lfs.github.com/spec/"):
                    raise ValueError(f"empty file or LFS pointer: {f.name}")
                info = zipfile.ZipInfo(f.relative_to(source).as_posix())
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with path.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        dest = out / sha / path.name
        dest.parent.mkdir(exist_ok=True)
        path.replace(dest)
        return dict(pack=name, url=dest.relative_to(out).as_posix(), sha256=sha,
                    bytes=dest.stat().st_size, file_count=len(files))


def build(config, art, out):
    default, direction = config["default_theme"], config["orientation"]
    if default not in THEMES or direction not in (*DIRECTIONS, "both"):
        raise ValueError("unknown default theme or orientation")
    wanted = set(DIRECTIONS if direction == "both" else [direction])
    if type(config["allow_runtime_theme_switch"]) is not bool:
        raise ValueError("allow_runtime_theme_switch must be boolean")
    cities = {c["id"]: c for c in config["cities"]}
    paths = [(directory, c["id"]) for c in cities.values() for directory in c["directories"]]
    mapping = dict(paths)
    if ("main" not in cities or len(cities) != len(config["cities"]) or len(paths) != len(mapping)
            or not all(re.fullmatch("[a-z0-9_]+", cid) for cid in cities)):
        raise ValueError("invalid or ambiguous city mapping")
    themes = {t["id"]: t for t in config["themes"]}
    if set(themes) != set(THEMES) or len(config["themes"]) != len(THEMES):
        raise ValueError("invalid themes")
    ready = [t for t in THEMES if wanted.issubset(themes[t]["orientations"])]
    if default not in ready:
        raise ValueError(f"{default}/{direction}: approved runtime exports missing")
    out.mkdir(parents=True, exist_ok=True)
    shared, entries = [], []
    for theme in ready:
        src = art / "themes" / theme / "runtime"
        legacy = theme == "dao_q" and not src.exists()
        if legacy:
            if wanted != {"landscape"}:
                raise ValueError("legacy dao_q only has landscape masters")
            src = art / "runtime"
        groups = {city: [] for city in cities}
        rest = []
        orientations = set()
        for f in sorted(src.rglob("*")):
            if not f.is_file() or f.suffix == ".meta" or f.name.endswith(".generation.json"):
                continue
            rel = f.relative_to(src)
            if not f.resolve().is_relative_to(src.resolve()):
                raise ValueError(f"unsafe export: {rel}")
            if rel.parts[0] == "ui" and rel.parts[1] in DIRECTIONS:
                if rel.parts[1] not in wanted:
                    continue
                if rel.name == f"layout.{rel.parts[1]}.json":
                    orientations.add(rel.parts[1])
            if rel.parts[0] == "maps":
                if rel.parts[1] not in mapping:
                    raise ValueError(f"unmapped map directory: {rel}")
                groups[mapping[rel.parts[1]]].append(f)
            elif pack_group(rel.as_posix()) == "core-boot":
                groups["main"].append(f)
            else:
                rest.append(f)
        if not legacy and orientations != wanted:
            raise ValueError(f"missing independent layout exports for {theme}")
        version = themes[theme]["version"]
        shared.append(dict(theme=theme, version=version, **pack(out, "pack_theme_" + theme, src, rest)))
        for city, files in groups.items():
            record = pack(out, f"pack_{theme}_city_{city}", src, files)
            startup = city == "main" and theme == default
            if startup and record["bytes"] > MAX_BOOT_PACKAGE_BYTES:
                raise ValueError("main city resource archive exceeds 4 MiB")
            entries.append(dict(theme=theme, city_id=city, city_name=cities[city]["name"],
                                version=version, startup=startup, **record))
    city_catalog = {"schema": 1, "cities": entries}
    theme_catalog = dict(schema=1, default_theme=default, orientation=direction,
                         allow_runtime_theme_switch=config["allow_runtime_theme_switch"],
                         themes=shared, unavailable=[t for t in THEMES if t not in ready])
    write_json(out / "city_pack_catalog.json", city_catalog)
    write_json(out / "theme_catalog.json", theme_catalog)
    return theme_catalog, city_catalog


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-DefaultTheme", choices=THEMES)
    parser.add_argument("-Orientation", choices=(*DIRECTIONS, "both"))
    args = parser.parse_args()
    cfg = json.loads((ROOT / "config/theme_build_config.json").read_text(encoding="utf-8"))
    if args.DefaultTheme:
        cfg["default_theme"] = args.DefaultTheme
    if args.Orientation:
        cfg["orientation"] = args.Orientation
    themes, cities = build(cfg, ROOT / "art", ROOT / "cdn-dist/themes")
    for item in themes["themes"] + cities["cities"]:
        print(item["pack"], item["bytes"], "startup" if item.get("startup") else "remote")
    print("Unavailable:", ", ".join(themes["unavailable"]))
