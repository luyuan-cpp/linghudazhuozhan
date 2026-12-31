"""Stage a disposable full Unity WebGL project, with a small registry and pinned feature packs."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

from fontTools import subset

ROOT = Path(__file__).resolve().parents[1]
CLIENT = ROOT / "client"
STAGE = ROOT / ".local/webcheck"
ART = ROOT / "art/runtime"
DIST = ROOT / "cdn-dist/themes"
LABELS = {"board": "对战场景", "heroes": "角色动作", "effects": "战斗特效",
          "results": "结算演出", "crest": "手记与胜利徽章", "monsters": "秘境动作", "journal": "灯笼挂饰"}
MAX_PACK = 8 * 1024**2


def group(key):
    if key.startswith(("ui/commercial-1to1/lobby/", "ui/commercial-1to1/feature_modal/",
                       "ui/spring-sound-toggle-v1/", "ui/spring-network-states-v1/")) or (
            key.startswith("ui/spring-wardrobe-portraits-v1/") and key.endswith("/sunset.png")) or key in (
            "effects/bubbles/skins/1189/00.png", "effects/bubbles/skins/1445/00.png",
            "ui/spring-mode-badges-v1/classic.png"):
        return "local"
    # The journal also displays the victory crest. Opening it must not pull a settlement panel.
    if key == "ui/spring-festival-v2/results/victory.png":
        return "crest"
    if key.startswith(("ui/commercial-1to1/settlement/", "ui/spring-festival-v2/results/", "ui/results/")):
        return "results"
    if key == "ui/spring-festival-v1/ornaments/lantern.png":
        return "journal"
    if key.startswith(("ui/spring-festival-v1/arena/", "ui/spring-festival-v1/courtyard/",
                       "ui/commercial-1to1/battle_hud/", "ui/spring-festival-v4/court-props/",
                       "ui/spring-festival-battle-status-v1/", "maps/town/", "items/battlefield/",
                       "runtime/battle-props-", "native-final-d48dead2/map-trigger-")):
        return "board"
    if key.startswith("ui/spring-mode-badges-v1/"):
        return "local"
    if key.startswith("characters/") and any(part in key for part in (
            "independent-battle-v1/", "independent-run-v1/", "-eliminated-v1/",
            "-carry-bun-v1/", "-bubble-capture-v1/")):
        return "heroes"
    if key.startswith(("creatures/spring-festival-boss-arrival-", "creatures/spring-festival-boss-bump-",
                       "creatures/spring-festival-boss-defeat-", "native-final-d48dead2/dew-jade-slime-secondary/")):
        return "monsters"
    if key.startswith("effects/"):
        return "effects"
    return None  # unused legacy art or already gated by the separate city catalog


def packs(src=ART, dest=DIST):
    startup = json.loads((dest / "city_pack_catalog.json").read_bytes())["cities"]
    if [c["theme"] for c in startup if c["startup"]] != ["dao_q"]:
        raise ValueError("Missing approved dao_q WebGL layout")
    groups = {name: [] for name in ("local", *LABELS)}
    for p in sorted(src.rglob("*.png")):
        key = p.relative_to(src).as_posix()
        category = group(key)
        if category:
            groups[category].append(key)
    plan = {"local": groups.pop("local"), "features": []}
    for name, keys in groups.items():
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for key in keys:
                data = (src / key).read_bytes()
                if not data.startswith(b"\x89PNG") or max(int.from_bytes(data[i:i+4], "big") for i in (16, 20)) > 2048:
                    raise ValueError(f"Unsupported sprite {key}")
                z.writestr(zipfile.ZipInfo(key), data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        data = buf.getvalue()
        if not keys or len(data) > MAX_PACK:
            raise ValueError(f"Empty or oversized {name} ({len(data)} bytes)")
        sha = hashlib.sha256(data).hexdigest()
        pack = "pack_dao_q_feature_" + name
        url = sha + "/" + pack + ".zip"
        (dest / sha).mkdir(exist_ok=True)
        (dest / url).write_bytes(data)
        plan["features"].append(dict(keys=keys, package=dict(pack=pack, theme="dao_q", city_id=name,
            city_name=LABELS[name], version="1", url=url, bytes=len(data), sha256=sha, file_count=len(keys))))
        print("WEB_FEATURE", name, len(keys), len(data))
    path = dest / "web_features.json"
    path.write_bytes(json.dumps(plan, ensure_ascii=False, separators=(",", ":")).encode())
    return path


def stage():
    marker = STAGE / ".linghu-split"
    if STAGE.exists() and not marker.is_file():
        raise ValueError("Expected a generated full player workspace")
    STAGE.mkdir(parents=True, exist_ok=True)
    marker.touch()
    target = STAGE / "client"
    for part in ["Assets", "Packages", "ProjectSettings", "global.json", "NuGet.Config"]:
        src = CLIENT / part
        if src.is_dir():
            shutil.copytree(src, target / part, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.gen.csproj"))
        elif src.is_file():
            shutil.copy2(src, target / part)
    # Keep gameplay strings, punctuation and the common GB2312 level-one character set.
    # Subset only the staged copy. Source font, GUID, native projects and UI captures are untouched.
    chars = "".join(p.read_text("utf8", errors="ignore") for base in (
        CLIENT / "Assets", ROOT / "server-battle", ROOT / "server-platform/go/lh_lobby")
        for p in base.rglob("*") if p.suffix in (".go", ".cs"))
    chars += "".join(bytes([a,b]).decode("gb2312", "ignore") for a in range(0xb0,0xd8) for b in range(0xa1,0xff))
    chars += "".join(chr(i) for lo,hi in [(32,127),(0x3000,0x3040),(0xff01,0xff60)] for i in range(lo,hi))
    font = "Assets/Resources/Fonts/LXGWWenKaiLite-Medium.ttf"
    subset.main([str(CLIENT / font), "--text=" + "".join(sorted(set(chars))), "--no-hinting",
                 "--name-IDs=*", "--output-file=" + str(target / font)])
    return target


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--unity")
    cli.add_argument("--cdn", default=os.getenv("LH_CITY_CDN_BASE", ""))
    args = cli.parse_args()
    plan = packs()
    if not args.unity:
        return
    project = stage()
    env = dict(os.environ, LH_WEB_FEATURES=str(plan), LH_CITY_CATALOG=str(DIST / "city_pack_catalog.json"),
               LH_CITY_CDN_BASE=args.cdn)
    subprocess.run([args.unity, "-batchmode", "-nographics", "-quit", "-projectPath", str(project),
                    "-buildTarget", "WebGL", "-executeMethod", "Linghu.Editor.LinghuSceneAndVerifyBuilder.BuildWebGL",
                    "-logFile", str(STAGE / "split.log")], env=env, cwd=ROOT, check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


if __name__ == "__main__":
    main()
