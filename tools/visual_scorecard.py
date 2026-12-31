"""Read-only Unity / master comparison. Does not edit or publish private artwork."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import quote

import numpy as np
from PIL import Image
from slice_commercial_ui_1to1 import purge_alpha_dust

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "art/runtime/ui/commercial-1to1"
SCREENS = {
    "lobby": ("大厅", "01_lobby"),
    "battle_hud": ("战斗", "02_battle_arena_hud"),
    "settlement": ("结算", "03_settlement_modal"),
    "feature_modal": ("试用", "04_feature_modal"),
    "city_consent": ("探险下载确认", "05_city_consent"),
    "city_connecting": ("探险下载连接", "06_city_connecting"),
    "city_retry": ("探险下载失败与重试", "07_city_retry"),
}
# Fixed native-size regions from slice_commercial_ui_1to1. Never optimize the
# screenshot offset for a lower error. Skip portraits, labels and dynamic slots.
STATIC = {
    "lobby": [(620, 0, 680, 184), (0, 0, 620, 184), (0, 1026, 1920, 54)],
    "settlement": [(480, 0, 712, 168), (0, 0, 215, 941), (1457, 0, 215, 941)],
    "feature_modal": [(780, 0, 120, 82), (0, 0, 185, 944), (1525, 198, 155, 746)],
}
HUD = [
    ("topBar", "top_bar.png", 17, 7, 82, 106),
    ("calloutBanner", "callout_banner.png", 405, 114, 90, 79),
    ("dpad", "dpad_compass.png", 23, 564, 311, 318),
]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pixels(path):
    with Image.open(path) as img:
        return np.asarray(img.convert("RGBA"))


def area(image, x, y, width, height):
    data = image[y:y+height, x:x+width]
    if data.shape != (height, width, 4) or x < 0 or y < 0:
        raise ValueError("sample outside image")
    return data


def blocks(screen, layout, master, shot):
    h, w = master.shape[:2]
    if screen != "battle_hud":
        shell = pixels(ROOT / "art/runtime" / layout["shellFile"])
        dx, dy = (1920-w)//2, (1080-h)//2
        for x, y, sw, sh in STATIC[screen]:
            yield (f"{x},{y}", area(master, x,y,sw,sh), area(shell, x,y,sw,sh),
                   area(shot, dx+x,dy+y,sw,sh))
        return
    for name, file, x, y, sw, sh in HUD:
        group = layout["groups"][name]
        gw, gh = group["size"]
        ox, oy = group["offset"]
        if group["anchor"] == "top-center":
            dx, dy = (1920-gw)//2 + ox, oy
        elif group["anchor"] == "bottom-left":
            dx, dy = ox, 1080-gh-oy
        else:
            raise ValueError("unsupported HUD anchor")
        yield (name, area(master, x,y,sw,sh),
               area(pixels(UI / screen / file), 0,0,sw,sh),
               area(shot, dx,dy,sw,sh))


def measure(screen, shot_path):
    layout = load_json(UI / screen / "layout.json")
    source = ROOT / layout["masterFile"]
    if digest(source) != layout["masterSha256"]:
        raise ValueError(f"recheck approved source for {screen}")
    master, shot = pixels(source), pixels(shot_path)
    h, w = master.shape[:2]
    if (w,h) != (layout["masterWidth"],layout["masterHeight"]) or shot.shape[:2] != (1080,1920):
        raise ValueError("unexpected dimensions")
    samples = []
    for name, ref, shell, capture in blocks(screen, layout, master, shot):
        # Apply exactly the slicer's alpha convention for measurement only.
        # Retain the unadjusted delta, including RGB beneath transparent pixels.
        raw_max = int(np.abs(ref.astype(np.int16)-shell).max())
        ref = purge_alpha_dust(ref)
        mask = ref[:,:,3] == 255
        if not np.any(mask):
            raise ValueError("empty sample")
        rgb = np.abs(ref[mask,:3].astype(np.int16)-capture[mask,:3])
        samples.append(dict(region=name, pixels=len(rgb), raw_rgba_max=raw_max,
                            shell_max=int(np.abs(ref.astype(np.int16)-shell).max()),
                            unity_max=int(rgb.max()), exact=int(np.all(rgb == 0,axis=1).sum()),
                            mean_abs_rgb=round(float(rgb.mean()),3)))
    return source, dict(master_size=[w,h], master_sha256=digest(source),
                        capture_sha256=digest(shot_path), samples=samples)


def compare(base, output):
    folder = base / "art/commercial-1to1/unity-captures"
    report = load_json(folder / "fidelity_capture_report.json")
    verification = load_json(base / "client/IntegrationReports/unity_batch_verification.json")
    if not report["ok"] or not verification["ok"] or len(report["screenshots"]) != len(SCREENS):
        raise ValueError("Unity batch did not pass")
    results = {}
    output.mkdir(parents=True,exist_ok=True)
    page = ['''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>灵葫大作战 · 横屏验收</title><style>
body{margin:2rem;background:#102523;color:#f7edd5;font:17px/1.6 system-ui}
h1,h2{color:#ffdb8e}section{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}
figure{margin:0}img{width:100%;display:block}a{color:#91dac9}small{color:#b7d8cf}
</style><h1>灵葫大作战 · 横屏验收</h1>
<p>左侧为已确认母图，右侧为 1920 × 1080 编辑器离屏渲染。单击图片可查看原始像素。场景使用测试快照，战斗母图只包含控件。</p>''']
    for screen, (label, stem) in SCREENS.items():
        shot = folder / (stem + "_1920x1080.png")
        if shot.name not in [Path(p).name for p in report["screenshots"]]:
            raise ValueError("unlisted capture")
        # The three city states share the approved feature modal and its exact static samples.
        master, result = measure("feature_modal" if screen.startswith("city_") else screen, shot)
        results[screen] = result
        samples = result["samples"]
        count = sum(s["pixels"] for s in samples)
        exact = sum(s["exact"] for s in samples)
        shell_max = max(s["shell_max"] for s in samples)
        engine_max = max(s["unity_max"] for s in samples)
        print(f"{screen} {exact}/{count} {100*exact/count:.2f}% shell={shell_max} unity={engine_max}")
        page.append(f"<h2>{label}</h2><p>静态采样精确匹配 {exact:,} / {count:,} 像素 · 底壳或切片最大差 {shell_max} · 引擎最大差 {engine_max}</p><section>")
        for desc, path in [("母图",master),("Unity",shot)]:
            url = quote(Path(os.path.relpath(path,output)).as_posix())
            page.append(f'<figure><a href="{url}"><img src="{url}" alt="{label}{desc}"></a><small>{desc} · {path.name}</small></figure>')
        page.append("</section>")
    (output / "compare.html").write_text("\n".join(page)+"\n</html>\n", encoding="utf-8",newline="\n")
    audit = dict(captured_utc=report["capturedAtUtc"], unity=verification,
                 checks=report["checks"], screens=results)
    (output / "visual_metrics.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
    return all(s["shell_max"] == 0 and s["unity_max"] == 0 for screen in results.values() for s in screen["samples"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--base", type=Path,default=ROOT/".local/verify",help="root containing client/ and art/ for this capture")
    cli.add_argument("--out", type=Path,default=ROOT/".local/verify")
    cli.add_argument("--strict",action="store_true",help="reject any nonzero sample")
    args=cli.parse_args()
    passed=compare(args.base.resolve(),args.out.resolve())
    print("SAMPLES_EXACT" if passed else "VISUAL_DIFFERENCES")
    if args.strict and not passed:
        raise SystemExit(1)
