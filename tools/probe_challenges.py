"""Play published workshop clients against loopback authority. Only player inputs drive combat."""
import json
import os
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright

import probe_squad as squad
from probe_squad import CONFIRM, EXTRA, Peer, UnityGuest

MIXED = "--unity-guest" in sys.argv
OUT = Path(".local/workshop-unity" if MIXED else ".local/workshop")
ALT = (1060, 855)
WORKSHOP = (1100, 895)


def action(p, path, point):
    with p.page.expect_response(lambda r: r.url.endswith("/" + path) and r.request.method == "POST",
                                timeout=45000) as result:
        p.tap(point)
    assert result.value.status == 200, (path, result.value.status)
    body = result.value.json()
    p.page.wait_for_timeout(250 if isinstance(p, UnityGuest) else 120)
    return body


def wait(p, condition, label, limit=24):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        if condition():
            return
        p.page.wait_for_timeout(35)
    raise AssertionError((label, p.frames, p.latest.get("tick"), p.latest.get("phase"), p.actions[-6:]))


def settled(p):
    return p.latest.get("phase") == "finished"


def start(p, old):
    wait(p, lambda: p.latest.get("players") and p.latest["room_id"] != old and
         all(m["connected"] for m in p.latest["players"]), "connected")


def open_code(p, url, code):
    p.load(url + "?room=" + code)
    challenge = action(p, "rooms/lookup", CONFIRM)["challenge"]
    assert challenge["code"] == code
    return challenge


def solo(p, code):
    start(p, None)
    s = p.latest
    assert s["challenge_code"] == code and s["affix"] == "standard" and s["bot_difficulty"] == "casual"
    assert len(s["players"]) == 2 and s["players"][1]["persona"] == "rusher" and 52 < s["remaining_sec"] <= 60
    return [(b["grid_x"], b["grid_y"]) for b in s["crates"]]


def solve(p):
    """First board has two cross shots. Escape the first hit with the free needle."""
    def me():
        return p.latest["players"][0]

    def step(axis, target):
        forward, back = ("d", "a") if axis == "x" else ("s", "w")
        for _ in range(4):
            start = int(me()[axis])
            if start == target:
                return
            key = forward if start < target else back
            p.page.keyboard.down(key)
            try:
                wait(p, lambda: int(me()[axis]) >= target if start < target else int(me()[axis]) <= target,
                     "moving to " + axis, 4)
            finally:
                p.page.keyboard.up(key)
            p.page.wait_for_timeout(260)
        assert int(me()[axis]) == target, (axis, me()["x"], me()["y"])

    p.page.bring_to_front()
    step("x", 2)
    step("y", 3)
    p.tap((1755, 855))
    wait(p, lambda: me()["state"] == "trapped", "first cross")
    assert len(p.latest["crates"]) == 2
    p.page.wait_for_timeout(650)
    p.page.keyboard.press("l")
    wait(p, lambda: me()["state"] == "alive" and me()["needles"] == 0, "self rescue")
    step("x", 3)
    p.tap((1755, 855))
    wait(p, lambda: settled(p), "clear")
    assert p.latest["winner_team"] == 1 and p.latest["bubbles_remaining"] == 2
    assert not p.latest["crates"]
    p.page.wait_for_timeout(200)
    p.shot("12-cleared")


def create_in_unity(p, puzzle):
    """Start another game from the full Unity settlement, using the in-game editor."""
    old = p.latest["room_id"]
    p.tap((960, 875))
    p.page.wait_for_timeout(900)
    p.tap((1660, 896))
    p.page.wait_for_timeout(300)
    p.shot("13-unity-workshop")
    p.tap(ALT)
    for _ in range(7):
        p.page.wait_for_timeout(200)
        p.tap(CONFIRM)
    p.page.wait_for_timeout(300)
    p.shot("14-unity-edit")
    saved = action(p, "workshop/challenges", CONFIRM)["challenge"]
    assert saved["title"] == "青竹奇阵" and saved["persona"] == "trickster"
    assert saved["affix"] == "chain_fire" and saved["seconds"] == 60
    p.page.wait_for_timeout(350)
    p.shot("15-unity-code")
    p.tap(CONFIRM)
    start(p, old)
    assert p.latest["challenge_code"] == saved["code"] and p.latest["affix"] == saved["affix"]
    assert len(p.latest["players"]) == 2 and p.latest["players"][1]["persona"] == saved["persona"]
    p.page.wait_for_timeout(350)
    p.tap((1755, 855))
    wait(p, lambda: settled(p), "unity solo result")
    p.page.wait_for_timeout(500)
    p.shot("16-unity-solo")
    print("UNITY_TEMPLATE_OK", p.latest["tick"], flush=True)

    old = p.latest["room_id"]
    p.tap((960, 875))
    p.page.wait_for_timeout(900)
    p.tap((1660, 896))
    p.page.wait_for_timeout(300)
    items = action(p, "workshop/challenges", CONFIRM)["challenges"]
    assert items[0] == saved and items[1] == puzzle
    p.page.wait_for_timeout(400)
    p.tap(ALT)
    p.page.wait_for_timeout(300)
    p.tap(CONFIRM)
    p.page.wait_for_timeout(300)
    p.shot("17-unity-puzzle")
    action(p, "workshop/play", CONFIRM)
    start(p, old)
    assert p.latest["puzzle_id"] == puzzle["puzzle_id"] and p.latest["bubbles_remaining"] == 4
    assert len(p.latest["crates"]) == 4
    p.page.wait_for_timeout(400)
    p.tap((1755, 855))
    wait(p, lambda: settled(p), "unity puzzle result")
    assert p.latest["bubbles_remaining"] == 3 and len(p.latest["crates"]) == 2
    p.page.wait_for_timeout(500)
    p.shot("18-unity-puzzle-result")
    print("UNITY_PUZZLE_OK", p.latest["tick"], flush=True)


def test(browser, url):
    h, friend = Peer(browser), Peer(browser)
    for p in (h, friend):
        p.page.on("requestfailed", lambda req: print("request failed", req.resource_type, req.failure, flush=True))
        p.page.on("console", lambda msg: print("browser error", msg.text.split("?")[0][:100], flush=True)
                  if msg.type == "error" else None)
    peers.extend([h, friend])
    h.load(url)
    h.tap(WORKSHOP)
    h.tap(ALT)
    for row in (0, 2, 3):
        h.tap((1120, 450 + 80*row))
    h.shot("01-settings")
    h.tap(CONFIRM)
    h.tap((1120, 530))
    h.shot("02-rules")
    preset = action(h, "workshop/challenges", CONFIRM)["challenge"]
    code = preset["code"]
    assert len(code) == 6 and preset["title"] == "月下奇阵" and preset["persona"] == "rusher"
    h.shot("03-code")
    friend_rules = open_code(friend, url, code)
    assert preset == friend_rules
    h.tap(CONFIRM)
    friend.tap(CONFIRM)
    board = solo(h, code)
    assert board == solo(friend, code) and board and h.latest["room_id"] != friend.latest["room_id"]
    assert h.latest["players"][0]["user_id"] != friend.latest["players"][0]["user_id"]
    wait(h, lambda: any(ev["kind"] == "ai_callout" for ev in (h.latest.get("events") or [])), "bot greeting")
    h.shot("04-solo")
    for p in (h, friend):
        p.page.keyboard.press("Space")
    wait(h, lambda: settled(h) and settled(friend), "two solo results")
    assert all(p.latest["winner_team"] == 2 for p in (h, friend))
    print("CHALLENGE_MATCHED separate rooms, equal rules and", len(board), "crates", flush=True)
    h.shot("05-result")
    h.tap(CONFIRM)
    rm = h.room("create", ALT)
    assert rm["practice"]["code"] == code and rm["room_code"] != code
    if MIXED:
        guest = UnityGuest(browser)
        peers.append(guest)
        guest.load(url + "full/?room=" + rm["room_code"])
        joined = guest.accept()
    else:
        guest = friend
        friend.tap(ALT)
        friend.tap((1650, 650))
        friend.tap(ALT)
        friend.page.keyboard.type(rm["room_code"])
        joined = friend.room("join", CONFIRM)
    assert [m["team_id"] for m in joined["members"]] == [1, 1]
    guest.room("ready", CONFIRM)
    h.wait_room(lambda r: len(r["members"]) == 2 and all(m["ready"] for m in r["members"]))
    h.shot("06-team")
    if MIXED:
        guest.shot("06-unity")
    h.tap(CONFIRM)
    wait(h, lambda: all(p.latest.get("room_id") == rm["room_id"] and
                       all(m["connected"] for m in p.latest["players"]) for p in (h, guest)), "teamed")
    for p in (h, guest):
        assert p.latest["challenge_code"] == code
        assert [m["is_bot"] for m in p.latest["players"]] == [False, False, True, True]
        assert [m["team_id"] for m in p.latest["players"]] == [1, 1, 2, 2]
    uid, ally = [m["user_id"] for m in joined["members"]]
    h.tap((1755, 855))
    wait(h, lambda: guest.player(uid)["state"] == "trapped", "trap")
    guest.skill("r")
    wait(h, lambda: h.player(ally)["rescues"] == 1, "rescue")
    h.page.keyboard.press("t")
    wait(h, lambda: guest.player(uid).get("combo_ticks"), "call")
    guest.skill("t")
    wait(h, lambda: h.player(uid).get("shield_ticks"), "shared shield")
    h.shot("07-duo")
    wait(h, lambda: not h.player(uid).get("shield_ticks"), "shield expires")
    h.tap((1755, 855))
    guest.tap((1755, 855))
    wait(h, lambda: settled(h) and settled(guest), "duo results")
    assert h.latest["tick"] == guest.latest["tick"] and h.latest["winner_team"] == guest.latest["winner_team"]
    h.shot("08-duo-result")
    if MIXED:
        guest.shot("08-unity-result")
    duo = dict(tick=h.latest["tick"], winner=h.latest["winner_team"], rescue=h.player(ally)["rescues"],
               combo=h.player(uid)["combo_used"])
    assert duo["combo"] and duo["rescue"] == 1
    print("CHALLENGE_DUO_OK", duo, flush=True)
    h.tap(ALT)
    h.tap(WORKSHOP)
    items = action(h, "workshop/challenges", CONFIRM)["challenges"]
    assert len(items) == 3 and items[0]["code"] == code
    h.tap(ALT)
    h.tap(CONFIRM)
    h.shot("09-puzzle")
    other = Peer(browser)
    peers.append(other)
    puzzle = open_code(other, url, items[1]["code"])
    assert puzzle == items[1] and puzzle["bubble_limit"] == 4
    action(h, "workshop/play", CONFIRM)
    action(other, "workshop/play", CONFIRM)
    start(h, rm["room_id"])
    start(other, None)
    assert h.latest["room_id"] != other.latest["room_id"]
    for key in ("crates", "walls", "puzzle_id", "bubbles_remaining"):
        assert h.latest[key] == other.latest[key]
    assert h.latest["puzzle_id"] == puzzle["puzzle_id"] and len(h.latest["crates"]) == 4
    h.shot("10-board")
    h.tap((1755, 855))
    solve(other)
    wait(h, lambda: settled(h), "failed puzzle result")
    assert not h.latest["winner_team"] and h.latest["bubbles_remaining"] == 3 and len(h.latest["crates"]) == 2
    h.shot("11-puzzle-result")
    if MIXED:
        create_in_unity(guest, puzzle)
    assert all(not p.errors and "resign" not in p.actions for p in peers)
    print("PUZZLE_SAME_BOARD_OK", puzzle["puzzle_id"], flush=True)
    report = dict(unity_guest=MIXED, solo_crates=len(board), persona=preset["persona"], seconds=preset["seconds"],
                  solo_rooms=2, duo=duo, puzzle_id=puzzle["puzzle_id"], bubble_limit=puzzle["bubble_limit"],
                  puzzle_rooms=2, failed_crates_left=len(h.latest["crates"]), cleared_in=2,
                  clear_tick=other.latest["tick"], frames=[p.frames for p in peers])
    if MIXED:
        report["unity_created_and_played"] = True
        report["unity_played_puzzle"] = True
    (OUT/"result.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    squad.OUT = OUT
    OUT.mkdir(exist_ok=True, parents=True)
    peers = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("LH_BROWSER", "chrome"), headless=True)
        try:
            test(browser, "http://127.0.0.1:" + sys.argv[1] + "/")
        except Exception:
            for i, p in enumerate(peers):
                print("peer", i, p.frames, p.errors[:2], p.actions[-6:])
                p.shot("debug-" + str(i))
            raise
        finally:
            browser.close()
