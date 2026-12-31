"""Run mirrored Monte Carlo matches in the real authoritative simulation."""
import argparse
import itertools
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BATTLE = ROOT / "server-battle"
STYLES = ("rusher", "farmer", "trickster")
AFFIXES = ("standard", "chain_fire", "speed_festival", "treasure_drop")


def sample(count, seed):
    rng = random.Random(seed)
    schedule = list(itertools.product(itertools.combinations(STYLES, 2), AFFIXES))
    rows = []
    for (a, b), affix in itertools.islice(itertools.cycle(schedule), count // 2):
        room = f"mc_{rng.getrandbits(64):016x}"
        for left, right in [(a, b), (b, a)]:
            rows.append(dict(Seed=room, A=left, B=right, Affix=affix))
    return rows


def simulate(rows):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "matches.json"
        path.write_text(json.dumps(rows), encoding="utf-8")
        source = Path(__file__).with_name("balance_overlay_test.go").resolve()
        overlay = Path(work) / "overlay.json"
        overlay.write_text(json.dumps({"Replace": {
            str(BATTLE / "internal/sim/balance_overlay_test.go"): str(source)
        }}), encoding="utf-8")
        subprocess.run(["go", "test", "-overlay", str(overlay), "-timeout=45m", "-count=1",
                        "-run=^TestMonteCarlo$", "./internal/sim"], cwd=BATTLE,
                       env={**os.environ, "LH_DUELS": str(path)}, check=True)
        return json.loads(path.read_text(encoding="utf-8"))


def report(rows, seed):
    n = len(rows)
    times = sorted(d["Tick"] / 20 for d in rows)
    traps = [d["FirstTrap"] / 20 for d in rows if d["FirstTrap"]]
    wins = []
    lines = [
        "# 经典房双人对照仿真",
        "",
        f"运行 python tools/balance_sim.py --count {n} --seed {seed}。Python 固定随机种子，{n//2} 组同图交换出生位，Go 战斗服原始 20 Hz 引擎逐帧执行 {n} 局。",
        "普通难度，三种初始人格，四种词缀等权。关闭针对人类的习惯教练，禁用外部模型。对照局只在结算时按真人身份折算收益，未实际发奖。",
        "",
        f"时长中位数 {statistics.median(times):.2f} 秒，P90 {times[int(n*.9)-1]:.2f} 秒。"
        f"30 秒内结束 {sum(t<=30 for t in times)/n:.2%}，超过 60 秒 {sum(t>60 for t in times)/n:.2%}，"
        f"触及时限 {sum(t>=180 for t in times)/n:.2%}，平局 {sum(d['Winner']==0 for d in rows)/n:.2%}。",
        f"发生受困的对局 {len(traps)}/{n}，首次受困中位数 {statistics.median(traps):.2f} 秒。" if traps else "没有观察到受困。",
        "",
        "| 初始人格 | 出场 | 胜率（含平局分母） | 负率 | 平率 | 场均外观币 | 场均手记经验 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for style in STYLES:
        subset = [(d, i) for d in rows for i, key in enumerate(("A", "B")) if d[key] == style]
        size = len(subset)
        win = sum(d["Winner"] == i+1 for d, i in subset) / size
        draw = sum(d["Winner"] == 0 for d, i in subset) / size
        wins.append(win)
        coins, xp = (statistics.mean(d[key][i] for d, i in subset) for key in ("Coins", "XP"))
        lines.append(f"| {style} | {size} | {win:.2%} | {1-win-draw:.2%} | {draw:.2%} | {coins:.2f} | {xp:.2f} |")
    gap = max(wins)-min(wins)
    lines += ["", f"胜率极差 {gap*100:.2f} 个百分点，8 个百分点门槛{'通过' if gap<=.08 else '未通过'}。平局过多时胜率差会失去区分度。",
              "", "| 词缀 | 平局率 | 时长中位数（秒） |", "|---|---:|---:|"]
    for affix in AFFIXES:
        group = [d for d in rows if d["Affix"] == affix]
        rate = sum(d["Winner"] == 0 for d in group) / len(group)
        lines.append(f"| {affix} | {rate:.2%} | {statistics.median(d['Tick'] for d in group)/20:.2f} |")
    lines += ["", "单挑首次淘汰即结束。没有真人留存、探险通关率、五分钟体验或商城转化数据，不能外推这些指标。"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=6000)
    parser.add_argument("--seed", type=int, default=20261231)
    args = parser.parse_args()
    if args.count < 24 or args.count % 24:
        parser.error("count must be a positive multiple of 24")
    result = simulate(sample(args.count, args.seed))
    content = report(result, args.seed)
    print(content)
    if args.count >= 5000:
        (ROOT / "docs/BALANCE_SIM.md").write_text(content, encoding="utf-8", newline="\n")
