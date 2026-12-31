"""Create native wx/tt game projects. Main package measurements include metadata and config."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

import sys
from build_town import ROOT, LOCAL, CLIENT, TOOLCHAIN, SRC, encoder, run
from verify_webgl import LIMIT

NATIVE = CLIENT / "MiniGame"
CHANNELS = {"wechat": ("wx", "WeChat"), "douyin": ("tt", "Douyin")}
ASSETS = {
    "desert": {"desert": "maps/desert/pieces/1004-cloud-stone-block.png"},
    "pig": {"pig": "maps/pig/pieces/9012-wooden-crate-v3.png"},
    "exploration": {"slime": "maps/exploration/creatures/30000-master-v1.png",
                    "boss": "maps/exploration/creatures/boss-extension/30006-master-v1.png"}
}


PACKAGES = ["battle", *ASSETS]


def dump(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def write(path, content):
    path.write_text(content + "\n", encoding="utf8", newline="\n")


def config(channel, release):
    sdk, _ = CHANNELS[channel]
    if not release:
        return dict(platform="minigame_" + channel, appid="", origin="http://127.0.0.1:19480")
    appid = os.getenv(sdk.upper() + "_APP_ID", "").strip()
    origin = os.getenv("LH_CLIENT_API_ORIGIN", "").strip().rstrip("/")
    if not re.fullmatch(sdk + r"[A-Za-z0-9]{8,64}", appid) or not re.fullmatch(
            r"https://[a-z0-9-]+(?:[.][a-z0-9-]+)*[.][a-z]{2,}", origin):
        raise ValueError(f"{channel} release requires real AppID and HTTPS API origin")
    if origin.endswith((".invalid", ".example", ".test", ".localhost")):
        raise ValueError("Use the deployed API domain")
    return dict(platform="minigame_" + channel, appid=appid, origin=origin)


def measure(root, release):
    cfg = json.loads((root / "game.json").read_bytes())
    groups = cfg.get("subPackages", cfg.get("subpackages", []))
    if sorted(g["name"] for g in groups) != sorted(PACKAGES):
        raise ValueError("Missing city")
    sizes = {key: 0 for key in ["main", *PACKAGES]}
    files = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        group = next((g["name"] for g in groups if name.startswith(g["root"])), "main")
        data = path.read_bytes()
        if release and path.suffix in (".js", ".json") and any(
                bad in data for bad in (b"127.0.0.1", b"localhost", b"dev_", b"APP_SECRET", b"http://")):
            raise ValueError("Preview code or secret reference in release: " + name)
        sizes[group] += len(data)
        files.append(dict(file=name, package=group, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
    if not all(0 < n <= LIMIT for n in sizes.values()):
        raise ValueError(f"Empty or oversized mini game package {sizes}")
    return dict(mode="release" if release else "preview", sdk_compiled=False,
                limit_bytes=LIMIT, sources_bytes=sizes, files=files)


def common(out):
    catalog = ROOT / "cdn-dist/themes"
    run(["node", str(SRC / "encode.cjs"), str(ROOT / "art/runtime"), str(out),
         str(TOOLCHAIN), str(catalog), "--mini"])
    town = out / "town.json"
    data = json.loads(town.read_bytes())
    town.unlink()
    data.pop("cityBase", None)
    for c in data["cities"]:
        if c["startup"]:
            continue
        name = c["city_id"]
        folder = out / name
        folder.mkdir()
        write(folder / "game.js", "// Resources are loaded only after the platform reports success.")
        archive = catalog / c["url"]
        if hashlib.sha256(archive.read_bytes()).hexdigest() != c["sha256"]:
            raise ValueError("City digest mismatch")
        c["files"] = {}
        with zipfile.ZipFile(archive) as z:
            for key, member in ASSETS[name].items():
                file = folder / (key + ".png")
                file.write_bytes(z.read(member))
                c["files"][key] = file.relative_to(out).as_posix()
        c["bytes"] = sum(p.stat().st_size for p in folder.iterdir())
    data["cities"] = [{k:v for k,v in c.items() if k in ("city_id","city_name","files","bytes","version")}
                      for c in data["cities"]]
    # Callback-driven native subpackage. Menu browsing and login do not fetch a board.
    battle = out / "battle"
    battle.mkdir()
    write(battle / "game.js", "// HUD, controls and in-match art.")
    keep = {"home", "modal", "1189", "1445", *data["heroes"]}
    actions = {"btn_place_bubble", "btn_kick_bubble", "btn_push_box", "btn_use_needle", "btn_back"}
    files = {}
    for key, rel in list(data["art"].items()):
        if key in keep or (key.startswith("btn_") and key not in actions):
            continue
        file = battle / Path(rel).name
        (out / rel).rename(file)
        files[key] = file.relative_to(out).as_posix()
        del data["art"][key]
    data["cities"].append(dict(city_id="battle", city_name="对战资源", files=files,
                                bytes=sum(p.stat().st_size for p in battle.iterdir())))
    write(out / "assets.js", "module.exports=" + dump(data) + ";")
    view = (SRC / "view.js").read_text("utf8")
    if view.count("export function view(") != 1:
        raise ValueError("View entry changed")
    write(out / "view.js", view.replace("export function view(", "exports.view=function view("))
    for module in ("channel.js", "runtime.js"):
        shutil.copyfile(NATIVE / module, out / module)


def package(shared, out, channel, settings, release):
    sdk, label = CHANNELS[channel]
    shutil.copytree(shared, out)
    shutil.copyfile(NATIVE / ("identity.js" if release else "preview.js"), out / "identity.js")
    write(out / "game.js", "require('./runtime.js').start(" + sdk + "," + dump(settings) +
          ",require('./assets.js')).catch(()=>"+sdk+".showToast({title:'加载失败，请重新进入',icon:'none'}));")
    groups = [dict(name=name, root=name+"/") for name in PACKAGES]
    key = "subPackages" if sdk == "tt" else "subpackages"
    write(out / "game.json", dump({"deviceOrientation":"landscape", key:groups}))
    write(out / "project.config.json", dump(dict(compileType="game", projectname="Linghu"+label,
          appid=settings["appid"], setting=dict(es6=True, minified=True, urlCheck=release))))
    return measure(out, release)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", choices=[*CHANNELS, "both"], default="both")
    parser.add_argument("--release", action="store_true")
    args = parser.parse_args()
    names = CHANNELS if args.channel == "both" else [args.channel]
    options = {k:config(k, args.release) for k in names}
    LOCAL.mkdir(exist_ok=True)
    run([sys.executable, "tools/build_theme_packs.py"])
    encoder()
    with tempfile.TemporaryDirectory(dir=LOCAL, prefix="mini-build-") as tmp:
        shared = Path(tmp) / "shared"
        shared.mkdir()
        common(shared)
        for name, settings in options.items():
            label = CHANNELS[name][1] + ("Release" if args.release else "Preview")
            out = Path(tmp) / label
            report = package(shared, out, name, settings, args.release)
            dest = CLIENT / "Builds" / label
            dest.parent.mkdir(exist_ok=True)
            if dest.exists():
                if dest.resolve() != dest or not (dest / "project.config.json").is_file():
                    raise ValueError("Unexpected build destination")
                old = Path(tempfile.mkdtemp(dir=LOCAL, prefix="previous-mini-"))
                dest.rename(old / label)
            out.rename(dest)
            if measure(dest, args.release) != report:
                raise ValueError("Copy mismatch")
            write(LOCAL / (label + ".json"), json.dumps(report, indent=2))
            print("MINI_PROJECT_OK", label, report["sources_bytes"])


if __name__ == "__main__":
    main()
