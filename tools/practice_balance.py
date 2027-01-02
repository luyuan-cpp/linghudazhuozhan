"""Paired, seeded runs of the production practice AI using Go's test overlay."""
import itertools
import json
import os
from pathlib import Path
import random
from statistics import median
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BATTLE = ROOT / "server-battle"
STYLES = ("trickster", "rusher", "farmer")
SEED = 419681


def simulate():
    seeds = random.Random(SEED).sample(range(100000, 1000000), 900)
    cases = []
    for i, code in enumerate(seeds):
        for a, b in itertools.permutations(STYLES, 2):
            cases.append(dict(Code=str(code), Seconds=(60, 90, 120)[i % 3],
                              Difficulty=("casual", "normal", "master")[i//3 % 3],
                              Affix=("standard", "chain_fire", "speed_festival", "treasure_drop")[i//9 % 4],
                              A=a, B=b))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "cases.json"
        overlay = Path(tmp) / "overlay.json"
        path.write_text(json.dumps(cases), encoding="utf8")
        overlay.write_text(json.dumps({"Replace": {
            str(BATTLE / "internal/sim/practice_overlay_test.go"): str(ROOT / "tools/practice_overlay_test.go")
        }}), encoding="utf8")
        subprocess.run(["go", "test", "-overlay", str(overlay), "-count=1", "-timeout=40m",
                        "-run=^TestPracticeSeries$", "./internal/sim"], check=True, cwd=BATTLE,
                       env=dict(os.environ, LH_PRACTICE_CASES=str(path), GOMAXPROCS="2"))
        return json.loads(path.read_text(encoding="utf8"))


def report(rows):
    assert len(rows) == 5400 and all(0 < r["Tick"] <= r["Seconds"]*20 + 1 for r in rows)
    lines = ["# 战术工坊双人对照", "",
             f"运行 `python tools/practice_balance.py`，种子 {SEED}。900 个不同挑战码，每码交换三种人格的两两对阵和双方站位，共 5,400 局。",
             "三档难度、三档时长和四种对称规则等量交叉。使用正式 Go 引擎，每秒 20 帧。青队两个席位由测试覆盖文件接管，两队分别使用相同人格的两名 AI。关闭外部军师和针对真人习惯的自适应。", "",
             "事先设定三种人格总体胜率差不超过 8 个百分点。平局计入分母。每局不得超过所选时长加一个逻辑帧。", "",
             "| 人格 | 出场 | 胜率 | 成功合体 |", "|---|---:|---:|---:|"]
    wins = []
    for style in STYLES:
        games = [(r, i) for r in rows for i, side in enumerate(("A", "B")) if r[side] == style]
        win = sum(r["Winner"] == i+1 for r, i in games)/len(games)
        cast = sum(r["Cast"][i] for r, i in games)/len(games)
        wins.append(win)
        lines.append(f"| {style} | {len(games)} | {win:.2%} | {cast:.2%} |")
    gap = max(wins)-min(wins)
    lines.extend(["", f"胜率差 {gap*100:.2f} 个百分点，{'通过' if gap <= .08 else '未通过'}预设门槛。", "",
                  "| 设定时长 | 中位时长 | 触及时限 | 平局率 | 出现救援 |", "|---|---:|---:|---:|---:|"])
    for t in (60, 90, 120):
        group = [r for r in rows if r["Seconds"] == t]
        n = len(group)
        lines.append(f'| {t} 秒 | {median(r["Tick"] for r in group)/20:.2f} 秒 | '
                     f'{sum(r["Tick"] >= t*20 for r in group)/n:.2%} | '
                     f'{sum(r["Winner"] == 0 for r in group)/n:.2%} | {sum(r["Rescues"] > 0 for r in group)/n:.2%} |')
    lines += ["", f'首次受困中位数 {median(r["FirstTrap"] for r in rows if r["FirstTrap"])/20:.2f} 秒，'
              f'首次淘汰中位数 {median(r["FirstOut"] for r in rows if r["FirstOut"])/20:.2f} 秒，均只统计发生过对应事件的对局。',
              "", "仅反映自动对战。真人协作难度、在线军师表现与设备手感不在此实验范围。工坊不发收益，平台服另用签名结算测试确认。"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    text = report(simulate())
    (ROOT / "docs/PRACTICE_BALANCE.md").write_bytes(text.encode())
    print("PRACTICE_BALANCE_OK 5400 runs, docs/PRACTICE_BALANCE.md")
