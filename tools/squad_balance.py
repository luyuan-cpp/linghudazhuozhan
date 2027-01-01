"""Mirrored full 2v2 matches on the authoritative Go server with test-only controls."""
import json
import os
import random
import statistics as stats
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BATTLE = ROOT / "server-battle"
SEED = 812734


def simulate():
    rng = random.Random(SEED)
    rows = []
    for _ in range(2500):
        seed = f"party_{rng.getrandbits(64):016x}"
        for a, b in [("rusher", "farmer"), ("farmer", "rusher")]:
            rows.append(dict(Seed=seed, A=a, B=b))
    with TemporaryDirectory() as tmp:
        data, overlay = [Path(tmp) / name for name in ("squads.json", "overlay.json")]
        data.write_text(json.dumps(rows), encoding="utf8")
        overlay.write_text(json.dumps({"Replace": {
            str(BATTLE / "internal/sim/squad_overlay_test.go"): str(ROOT / "tools/squad_overlay_test.go")
        }}), encoding="utf8")
        subprocess.run(["go", "test", "-overlay", str(overlay), "-count=1", "-timeout=40m",
                        "-run=^TestSquadBalance$", "./internal/sim"], check=True, cwd=BATTLE,
                       env=dict(os.environ, LH_SQUADS=str(data)))
        return json.loads(data.read_text(encoding="utf8"))


def report(rows):
    n = len(rows)
    def median(key):
        values = [r[key] / 20 for r in rows if r[key]]
        return f"{stats.median(values):.2f} 秒" if values else "无样本"

    def rate(key):
        return sum(bool(r[key]) for r in rows) / n

    times = sorted(r["Tick"] / 20 for r in rows)
    lines = [
        "# 四人组队对照仿真", "",
        f"运行 python tools/squad_balance.py，种子 {SEED}，主城连锁词缀，{n//2} 张图各交换一次队伍，合计 {n} 局。",
        "使用 Go 权威引擎 20 Hz 对战。双方各带一位 trickster，另一位分别采用 rusher 尽早开阵和 farmer 等到 16 秒或救援后开阵。每 350 毫秒观察一次，队友被困至少 250 毫秒后尝试飞针。关闭慢脑和针对真人的适应调整。", "",
        "预设检查项为两种组合的胜率差不超过 8 个百分点，首个合体机会在 8 秒内开放，每队最多成功一次。胜率包含平局分母。", "",
        "| 组合 | 胜率 | 开阵率 |", "|---|---:|---:|"
    ]
    rates = []
    for style in ("rusher", "farmer"):
        wins = sum(r["Winner"] == (1 if r["A"] == style else 2) for r in rows) / n
        casts = sum(r["Cast"][int(r["B"] == style)] for r in rows) / n
        rates.append(wins)
        lines.append(f"| {style} + trickster | {wins:.2%} | {casts:.2%} |")
    gap = abs(rates[0]-rates[1])
    lines += ["", f"胜率差 {gap*100:.2f} 个百分点，门槛{'通过' if gap <= .08 else '未通过'}。平局率 {1-rate('Winner'):.2%}。",
              f"时长中位数 {median('Tick')}，P90 为 {times[int(.9*n)-1]:.2f} 秒。30 秒内结束 {sum(t<=30 for t in times)/n:.2%}，超过一分钟 {sum(t>60 for t in times)/n:.2%}，触及时限 {sum(t>=180 for t in times)/n:.2%}。",
              f"首次受困中位数 {median('FirstTrap')}，首次出局中位数 {median('FirstOut')}，按有对应事件的对局统计。",
              f"发生救援 {rate('Saves'):.2%}，发生飞针救援 {rate('Remote'):.2%}。总计 {sum(r['Saves'] for r in rows)} 次救援，其中飞针 {sum(r['Remote'] for r in rows)} 次。",
              f"按正式结算公式每人每局平均获得 {stats.mean(r['Coins'] for r in rows)/4:.2f} 外观币和 {stats.mean(r['XP'] for r in rows)/4:.2f} 手记经验，未发放资产。", "",
              "该实验同时改变人格和出招策略，不能单独归因于大招时机。短局占比和真人协同难度需线下试玩复核。"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    result = report(simulate())
    (ROOT / "docs/SQUAD_BALANCE.md").write_bytes(result.encode())
    print(result)
