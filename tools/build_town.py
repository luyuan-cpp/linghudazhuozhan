"""Build the playable Unity WebGL entry and publish it only after the whole directory passes."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from fontTools import subset
from verify_webgl import ROOT, publish


CLIENT = ROOT / "client"
SRC = CLIENT / "WebBoot"
LOCAL = ROOT / ".local"
PROJECT = LOCAL / "town"
TOOLCHAIN = LOCAL / "town-tools"
INPUTS = {
    "WebBoot/BootLoop.cs": "Assets",
    "WebBoot/Editor/BuildTown.cs": "Assets/Editor",
    "WebBoot/Town.jslib": "Assets/Plugins/WebGL",
    "Assets/Scripts/Gameplay/LinghuLocalSandbox.cs": "Assets",
    "Assets/Scripts/Network/LinghuProtocolDtos.cs": "Assets",
    "ProjectSettings/ProjectVersion.txt": "ProjectSettings",
    "global.json": ".",
    "NuGet.Config": ".",
}
MODULES = {"dependencies": {"com.unity.modules.jsonserialize": "1.0.0"}}


def stage():
    marker = PROJECT / ".linghu-town"
    if PROJECT.exists() and not marker.is_file():
        raise ValueError("Not a generated town project")
    for directory in (*INPUTS.values(), "Packages"):
        (PROJECT / directory).mkdir(parents=True, exist_ok=True)
    marker.touch()
    for file, target in INPUTS.items():
        shutil.copy2(CLIENT / file, PROJECT / target)
    (PROJECT / "Packages/manifest.json").write_text(json.dumps(MODULES), encoding="utf-8")


def run(args):
    subprocess.run(args, cwd=ROOT, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def encoder():
    TOOLCHAIN.mkdir(exist_ok=True)
    manifests = ("package.json", "package-lock.json")
    current = all((TOOLCHAIN / "node_modules" / lib / "package.json").exists() for lib in ("sharp", "terser"))
    for name in manifests:
        lock = ROOT / "tools/web" / name
        local = TOOLCHAIN / name
        if not local.exists() or local.read_bytes() != lock.read_bytes():
            shutil.copy2(lock, local)
            current = False
    if not current:
        run([shutil.which("npm") or "npm", "ci", "--prefix", str(TOOLCHAIN),
             "--no-audit", "--no-fund", "--ignore-scripts", "--include=optional"])


def package_script(source, target):
    # Keep source modules readable and shrink only the published WebGL copy.
    run(["node", str(TOOLCHAIN / "node_modules/terser/bin/terser"), str(source),
         "--module", "--compress", "--mangle", "--output", str(target)])


def assemble(dest):
    for file, target in INPUTS.items():
        if (CLIENT / file).read_bytes() != (PROJECT / target / Path(file).name).read_bytes():
            raise ValueError("Unity sources changed. Rebuild the town player.")
    encoder()
    shutil.copytree(PROJECT / "Town/Build", dest / "Build")
    entries = ["index.html", "town.js", "view.js", "cities.js", "online.js"]
    for name in entries:
        if name.endswith(".js"):
            package_script(SRC / name, dest / name)
        else:
            shutil.copy2(SRC / name, dest / name)
    run(["node", str(SRC / "encode.cjs"), str(ROOT / "art/runtime"), str(dest),
         str(TOOLCHAIN), str(ROOT / "cdn-dist/themes")])
    chars = "".join((dest / name).read_text(encoding="utf-8") for name in [*entries, "town.json"])
    subset.main([str(CLIENT / "Assets/Resources/Fonts/LXGWWenKaiLite-Medium.ttf"),
                 "--text=" + "".join(sorted(set(chars))) + "0123456789", "--flavor=woff2",
                 "--no-hinting", "--name-IDs=*", "--output-file=" + str(dest / "town.woff2")])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--unity", default=os.environ.get("UNITY_EDITOR_EXE"))
    parser.add_argument("--pack-existing", action="store_true", help="Repack already compiled matching inputs")
    args = parser.parse_args()
    if not args.pack_existing:
        if not args.unity:
            parser.error("Set UNITY_EDITOR_EXE or pass --unity")
        stage()
        run([args.unity, "-batchmode", "-nographics", "-quit", "-projectPath", str(PROJECT),
             "-buildTarget", "WebGL", "-executeMethod", "BuildTown.Run",
             "-logFile", str(PROJECT / "build.log")])
    with tempfile.TemporaryDirectory(dir=LOCAL, prefix="town-output-") as temp:
        assemble(Path(temp))
        audit = publish(Path(temp))
        print("TOWN_BUDGET_OK headroom_bytes=", audit["limit_bytes"] - audit["distribution_bytes"])


if __name__ == "__main__":
    main()
