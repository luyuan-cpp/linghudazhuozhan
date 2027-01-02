"""Drive the real workshop with two isolated Chrome profiles. No game-state injection."""
import json
import os
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright

import probe_squad as squad
from probe_squad import CONFIRM, EXTRA, Peer, UnityGuest
from probe_challenges import ALT, WORKSHOP, action, wait, start, settled

MIXED = "--unity-guest" in sys.argv
OUT = Path(".local/editor-mixed" if MIXED else ".local/editor")
MINE = (1120, 450)
BRUSH, UNDO, LIMIT, DONE = (1530, 875), (1530, 1014), (1760, 1014), (1755, 855)


def cell(x, y, unity_height=None):
    if unity_height:
        tile = unity_height / 17.96
        return (960+(x-7)*tile, 540+(y-6+1.05)*tile)
    return (960+(x-7)*61.4, 562+(y-6)*61.4)


def coords(items, prefix=""):
    return sorted((c[prefix+"x"], c[prefix+"y"]) for c in items)


def board(s):
    return (coords(s["crates"], "grid_"), coords(s["walls"] or []), s["bubbles_remaining"])


def wait_code(p, revision):
    end = time.monotonic() + 18
    while time.monotonic() < end:
        if receipts:
            data = receipts.pop(0).json()
            for item in data.get("puzzles", []):
                if item["spec_revision"] == revision and item["status"] == "published":
                    assert len(item["challenge_code"]) == 6 and item["challenge_code"].isdigit()
                    p.page.wait_for_timeout(350)
                    return item
        p.page.wait_for_timeout(80)
    raise AssertionError("No publication receipt")


def capture(r):
    if r.request.method == "POST" and r.url.endswith("/workshop/mine") and r.status == 200:
        receipts.append(r)


def test(h, friend, url):
    h.page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=url.rstrip("/"))
    h.load(url)
    h.tap(WORKSHOP)
    assert action(h, "workshop/mine", MINE)["puzzles"] == []
    h.tap(CONFIRM)
    h.shot("01-new")
    for xy in ((1, 1), (3, 1), (1, 3), (8, 7)):
        h.tap(cell(*xy))
    h.tap(BRUSH)
    h.tap(cell(4, 4))
    h.tap(cell(9, 9))
    h.tap(UNDO)
    h.tap(LIMIT)
    h.shot("02-grid")
    h.tap(DONE)
    draft = action(h, "workshop/save", ALT)["puzzle"]
    assert draft["status"] == "draft" and draft["spec_revision"] == 1
    assert coords(draft["crates"]) == [(1, 3), (3, 1), (8, 7)]
    assert coords(draft["walls"]) == [(4, 4)] and draft["bubble_limit"] == 4
    h.shot("03-draft")
    if not MIXED:
        friend.load(url)
        friend.tap(WORKSHOP)
        assert action(friend, "workshop/mine", MINE)["puzzles"] == []
        friend.shot("03-private")
    h.load(url)
    h.tap(WORKSHOP)
    saved = action(h, "workshop/mine", MINE)["puzzles"]
    assert len(saved) == 1 and not saved[0]["challenge_code"] and saved[0]["puzzle_id"] == draft["puzzle_id"]
    h.tap(CONFIRM)
    h.tap(DONE)
    trial = action(h, "workshop/play", CONFIRM)
    assert trial["is_author_verify"]
    start(h, None)
    assert board(h.latest)[0] == coords(draft["crates"])
    h.tap(DONE)
    wait(h, lambda: settled(h), "failed proof")
    assert not h.latest["winner_team"] and len(h.latest["crates"]) == 1
    h.page.wait_for_timeout(400)
    trial_tick = h.latest["tick"]
    h.shot("04-failure")
    print("DRAFT_REOPENED_AND_FAILED", h.latest["tick"], flush=True)
    h.tap(CONFIRM)
    h.tap(BRUSH)
    h.tap(BRUSH)
    h.tap(cell(8, 7))
    h.shot("05-revised")
    h.tap(DONE)
    h.page.on("response", capture)
    with h.page.expect_response(lambda r: r.url.endswith("/workshop/play") and r.request.method == "POST") as room:
        revised = action(h, "workshop/save", CONFIRM)["puzzle"]
    assert revised["spec_revision"] == 2 and revised["status"] == "draft"
    assert revised["puzzle_id"] == draft["puzzle_id"] and room.value.json()["is_author_verify"]
    start(h, trial["room_id"])
    proof = h.latest
    layout = board(proof)
    assert layout[0] == [(1, 3), (3, 1)] and (4, 4) in layout[1] and layout[2] == 4
    h.shot("06-proof")
    h.tap(DONE)
    wait(h, lambda: settled(h), "author clear")
    assert h.latest["winner_team"] == 1 and h.latest["bubbles_remaining"] == 3
    issued = wait_code(h, 2)
    assert issued["puzzle_id"] == draft["puzzle_id"] and issued["clears"] == 1
    h.shot("07-published")
    h.tap(CONFIRM)
    h.page.wait_for_timeout(400)
    invite = h.page.evaluate("navigator.clipboard.readText()")
    assert invite == url + "?room=" + issued["challenge_code"]
    h.shot("08-shared")
    print("AUTHOR_PUBLISHED", h.latest["tick"], "share link copied", flush=True)
    friend.load(invite.replace("/?room=", "/full/?room=") if MIXED else invite)
    found = action(friend, "rooms/lookup", CONFIRM)["challenge"]
    assert found["code"] == issued["challenge_code"] and found["revision"] == 2
    if not MIXED:
        # The share URL and the manual six digits must resolve to exactly the same revision.
        friend.load(url)
        friend.tap((1650, 650))
        friend.tap(ALT)
        friend.page.keyboard.type(issued["challenge_code"])
        friend.shot("09-code")
        assert action(friend, "rooms/lookup", CONFIRM)["challenge"] == found
    friend.shot("09-challenge")
    if MIXED:
        friend.tap(CONFIRM)
        friend.page.wait_for_timeout(700)
    join = action(friend, "workshop/play", CONFIRM)
    assert not join["is_author_verify"] and join["room_id"] != proof["room_id"]
    start(friend, None)
    assert friend.latest["puzzle_id"] == draft["puzzle_id"] and board(friend.latest) == layout
    assert friend.latest["players"][0]["user_id"] != proof["players"][0]["user_id"]
    friend.page.wait_for_timeout(400)
    friend.shot("10-friend")
    friend.tap(DONE)
    wait(friend, lambda: settled(friend), "friend clear")
    assert friend.latest["winner_team"] == 1 and friend.latest["bubbles_remaining"] == 3
    friend.page.wait_for_timeout(700)
    friend.shot("11-cleared")
    for _ in range(5):
        p = action(h, "workshop/mine", ALT)["puzzles"][0]
        if p["clears"] == 2:
            break
        h.tap(CONFIRM)
        h.page.wait_for_timeout(650)
    assert p["clears"] == 2 and p["challenge_code"] == issued["challenge_code"]
    assert not h.errors and not friend.errors
    report = dict(unity_friend=MIXED, saved_then_reloaded=True, initial_failed_tick=trial_tick,
                  revision=p["spec_revision"], crates=layout[0], wall=[4,4], bubble_limit=layout[2],
                  author_tick=h.latest["tick"], friend_tick=friend.latest["tick"], clears=p["clears"],
                  distinct_users=True, same_layout=True, copied_six_digit_invite=True,
                  bubbles_used=[1, 1], zip_requests=[len(h.archives), len(friend.archives)])
    if not MIXED:
        report.update(manual_code_matches_link=True, draft_private=True)
    if MIXED:
        unity_editor(friend)
        report["unity_authored"] = True
    assert not h.errors and not friend.errors
    (OUT/"result.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print("EDITOR_OK", report, flush=True)


def unity_editor(p):
    old = p.latest["room_id"]

    def tap(where):
        p.tap(where)
        p.page.wait_for_timeout(350)

    tap((960, 875))
    tap((1660, 896))
    p.shot("12-unity-workshop")
    assert action(p, "workshop/mine", EXTRA)["puzzles"] == []
    tap(CONFIRM)
    # The canvas can be 16:10. The camera fits the full height, while
    # the action cluster is anchored to the lower edge of the safe area.
    height = p.canvas["height"] * 1920 / p.canvas["width"]

    def bottom(point):
        tap((point[0], point[1] + (height - 1080)/2))

    tap(cell(3, 1, height))
    tap(cell(1, 3, height))
    bottom(BRUSH)
    tap(cell(6, 6, height))
    tap(cell(7, 7, height))
    bottom(UNDO)
    bottom(LIMIT)
    p.shot("13-unity-grid")
    tap(DONE)
    saved = action(p, "workshop/save", ALT)["puzzle"]
    assert coords(saved["crates"]) == [(1, 3), (3, 1)] and coords(saved["walls"]) == [(6, 6)], (saved["crates"], saved["walls"])
    assert saved["bubble_limit"] == 4 and saved["status"] == "draft"
    p.shot("14-unity-draft")
    ticket = action(p, "workshop/play", CONFIRM)
    assert ticket["is_author_verify"]
    start(p, old)
    assert p.latest["puzzle_id"] == saved["puzzle_id"]
    tap(DONE)
    wait(p, lambda: settled(p), "Unity proof")
    assert p.latest["winner_team"] == 1
    p.page.wait_for_timeout(550)
    p.shot("15-unity-proof")
    p.page.on("response", capture)
    tap((960, 875))
    item = wait_code(p, 1)
    assert item["puzzle_id"] == saved["puzzle_id"]
    tap(CONFIRM)
    p.shot("16-unity-share")
    print("UNITY_EDITOR_OK", p.latest["tick"], flush=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    squad.OUT = OUT
    receipts = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("LH_BROWSER", "chrome"), headless=True)
        peers = [Peer(browser), (UnityGuest if MIXED else Peer)(browser)]
        try:
            test(*peers, "http://127.0.0.1:" + sys.argv[1] + "/")
        except Exception:
            for i, p in enumerate(peers):
                print("peer", i, p.frames, p.errors[:2], p.actions[-6:])
                p.shot("debug-" + str(i))
            raise
        finally:
            browser.close()
