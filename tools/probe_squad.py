"""Drive four isolated WebGL sessions against the real loopback services. No state injection."""
import json
import os
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright

MIXED = "--unity-guest" in sys.argv
OUT = Path(".local/squad-mixed" if MIXED else ".local/squad")
CONFIRM = (1390, 855)
EXTRA = (545, 749)


class Peer:
    def __init__(self, browser):
        self.page = browser.new_page(viewport={"width": 1920, "height": 1080})
        self.page.set_default_timeout(20000)
        self.latest, self.frames, self.errors, self.actions = {}, 0, [], []
        self.page.on("pageerror", lambda exc: self.errors.append(str(exc)[:140]))
        self.archives = []
        self.page.on("request", lambda req: self.archives.append(req.resource_type)
                     if req.url.split("?")[0].endswith(".zip") else None)
        self.page.on("websocket", self.on_socket)

    def on_socket(self, socket):
        def read(payload):
            frame = json.loads(payload)
            if frame.get("players"):
                self.latest = frame
                self.frames += 1
        socket.on("framereceived", read)
        socket.on("framesent", lambda raw: self.actions.append(json.loads(raw).get("cmd")))

    def load(self, url):
        self.page.goto(url, wait_until="networkidle", timeout=60000)
        self.page.locator("#status").wait_for(state="detached", timeout=60000)
        self.page.locator("#game").wait_for(state="visible")

    def tap(self, point):
        self.page.mouse.click(*point)

    def skill(self, key):
        self.tap((1635, 303))

    def shot(self, name):
        self.page.screenshot(path=OUT / (name + ".png"), timeout=15000)

    def room(self, route, point=None):
        with self.page.expect_response(lambda r: r.url.endswith("/rooms/" + route)
                                       and r.request.method == "POST") as seen:
            if point:
                self.tap(point)
        response = seen.value
        assert response.status == 200, (route, response.status)
        result = response.json()["room"]
        self.page.wait_for_timeout(80)
        return result

    def wait_room(self, check):
        for _ in range(14):
            if check(self.room("status")):
                return
        raise AssertionError("room never reached expected status")

    def player(self, user):
        return next((p for p in self.latest.get("players", []) if p["user_id"] == user), {})


class UnityGuest(Peer):
    def load(self, url):
        self.page.goto(url, wait_until="networkidle", timeout=90000)
        self.page.locator("#unity-loading-container").wait_for(state="hidden", timeout=90000)
        self.page.wait_for_timeout(3500)
        self.canvas = self.page.locator("#unity-canvas").bounding_box()
        self.shot("00-invite")

    def tap(self, point):
        x, y = point
        c = self.canvas
        scale = c["width"]/1920
        self.page.mouse.click(c["x"] + x*scale, c["y"] + c["height"]/2 + (y-540)*scale, delay=200)

    def accept(self):
        self.room("lookup", CONFIRM)
        self.page.wait_for_timeout(1400)
        self.shot("00-consent")
        return self.room("join", CONFIRM)

    def skill(self, key):
        self.page.keyboard.down(key)
        self.page.wait_for_timeout(200)
        self.page.keyboard.up(key)


def play(peers, url, drop):
    host = peers[0]
    host.load(url)
    host.tap((1650, 650))
    host.tap(EXTRA)
    initial = host.room("create", CONFIRM)
    assert initial["two_vs_two"] and len(initial["room_code"]) == 6
    host.uid = initial["host_user_id"]
    for i, guest in enumerate(peers[1:], 1):
        if isinstance(guest, UnityGuest):
            guest.load(url + "full/?room=" + initial["room_code"])
            room = guest.accept()
        else:
            if i == 2:
                guest.load(url)
                guest.tap((1650, 650))
                guest.tap((1050, 855))
                guest.page.keyboard.type(initial["room_code"])
            else:
                guest.load(url + "?room=" + initial["room_code"])
            room = guest.room("join", CONFIRM)
        assert room["two_vs_two"] and len(room["members"]) == i+1
        guest.uid = room["members"][-1]["user_id"]
    assert len({p.uid for p in peers}) == 4
    print("WEBGL_FOUR_JOINED invitations=2 manual=1", flush=True)
    host.wait_room(lambda r: len(r["members"]) == 4)
    peers[1].wait_room(lambda r: len(r["members"]) == 4)
    peers[1].room("ready", CONFIRM)
    room = host.room("partner", EXTRA)
    assert [m["ready"] for m in room["members"]] == [True, False, False, False]
    assert [m["team_id"] for m in room["members"]] == [1, 2, 2, 1]
    for guest in peers[1:]:
        guest.wait_room(lambda r: r["team_revision"] == room["team_revision"])
        guest.room("ready", CONFIRM)
    host.wait_room(lambda r: all(m["ready"] for m in r["members"]))
    host.shot("01-teams")
    host.tap(CONFIRM)
    def wait_for(label, check, timeout=16):
        end = time.monotonic()+timeout
        while time.monotonic()<end:
            if all(check(p) for p in peers):
                print(label, [p.latest.get("tick") for p in peers], flush=True)
                return
            host.page.wait_for_timeout(35)
        raise AssertionError((label, [p.frames for p in peers], [p.actions[-5:] for p in peers]))
    wait_for("FOUR_CONNECTED", lambda p: len(p.latest.get("players", [])) == 4 and
             all(m["connected"] and not m["is_bot"] for m in p.latest["players"]))
    for p in peers:
        assert p.latest["room_id"] == room["room_id"]
        assert [p.player(m["user_id"])["team_id"] for m in room["members"]] == [1, 2, 2, 1]
    ally = peers[3]
    # Transport loss must revoke the old session and leave the team intact.
    drop.write_bytes(ally.uid.encode())
    wait_for("PARTNER_OFFLINE", lambda p: p == ally or not p.player(ally.uid)["connected"], 5)
    prior = ally.frames
    wait_for("RECONNECTED", lambda p: ally.frames > prior and p.player(ally.uid)["connected"])
    assert ally.player(ally.uid)["team_id"] == 1
    origin = host.player(host.uid)["x"]
    host.page.keyboard.down("d")
    try:
        wait_for("MOVEMENT", lambda p: p.player(host.uid)["x"] > origin + .3)
    finally:
        host.page.keyboard.up("d")
    host.tap((1755, 855))
    wait_for("TRAPPED", lambda p: p.player(host.uid)["state"] == "trapped")
    ally.shot("02-rescue")
    ally.skill("r")
    wait_for("RESCUED", lambda p: p.player(host.uid)["state"] == "alive" and
             p.player(ally.uid)["rescues"] == 1 and p.player(ally.uid)["needles"] == 0 and
             p.player(host.uid)["needles"] == 1)
    host.page.keyboard.press("t")
    wait_for("CALL", lambda p: p.player(host.uid).get("combo_ticks", 0) > 0)
    ally.skill("t")
    wait_for("CAST", lambda p: all(p.player(m.uid).get("shield_ticks", 0) > 0 for m in (host, ally)))
    host.shot("03-combo")
    if MIXED:
        ally.shot("03-unity")
    assert all(any(ev["kind"] == "combo_cast" for ev in p.latest["events"]) for p in peers)
    for enemy in peers[1:3]:
        enemy.page.keyboard.press("Space")
    wait_for("BOTH_TRAPPED", lambda p: all(p.player(m.uid)["state"] == "trapped" for m in peers[1:3]))
    wait_for("FINISHED", lambda p: p.latest.get("phase") == "finished")
    assert len({p.latest["tick"] for p in peers}) == 1
    for i, peer in enumerate(peers):
        assert peer.latest["winner_team"] == 1 and peer.player(ally.uid)["rescues"] == 1
        assert all(peer.player(m.uid)["state"] == "dead" for m in peers[1:3])
        assert peer.player(host.uid)["combo_used"] and peer.player(ally.uid)["combo_used"]
        assert not peer.errors and "resign" not in peer.actions
        peer.shot(f"04-result-{i+1}")
    # TestLiveParty independently checks that the signed settlement was processed.
    data = dict(full_unity_guest=MIXED, tick=host.latest["tick"], winner=1, teams=[1, 2, 2, 1], rescues=1, reconnected=True,
                frames=[p.frames for p in peers], actions=[list(p.actions) for p in peers])
    downloads = [len(p.archives) for p in peers]
    # A guest may vote first. No duplicate join via the public code, no automatic host vote.
    new = peers[1].room("rematch", CONFIRM)
    assert new["room_id"] != room["room_id"] and not new.get("room_code")
    assert new["round"] == 2 and new["jade_wins"] == 1 and not new.get("red_wins")
    assert new["map_id"] == room["map_id"] and new["host_user_id"] == host.uid
    assert [m["ready"] for m in new["members"]] == [False, True, False, False]
    assert not peers[1].room("ready", CONFIRM)["members"][1]["ready"]
    assert peers[1].room("ready", CONFIRM)["members"][1]["ready"]
    for p in (host, peers[2], ally):
        confirmed = p.room("rematch", (1290, 855) if isinstance(p, UnityGuest) else CONFIRM)
        assert confirmed["room_id"] == new["room_id"]
        assert [m["user_id"] for m in confirmed["members"]] == [q.uid for q in peers]
    host.wait_room(lambda r: all(m["ready"] for m in r["members"]))
    host.shot("05-rematch")
    if MIXED:
        ally.shot("05-unity")
    host.tap(CONFIRM)
    wait_for("ROUND_TWO", lambda p: p.latest.get("room_id") == new["room_id"] and
             len(p.latest["players"]) == 4 and all(m["connected"] and not m["is_bot"] for m in p.latest["players"]))
    for p in peers:
        assert [p.player(q.uid)["team_id"] for q in peers] == data["teams"]
        assert all(m["needles"] == 1 and m["rescues"] == 0 and not m.get("combo_used") and
                   not m.get("shield_ticks") for m in p.latest["players"])
    host.tap((1755, 855))
    wait_for("SECOND_TRAP", lambda p: p.player(host.uid)["state"] == "trapped")
    ally.skill("r")
    wait_for("SECOND_RESCUE", lambda p: p.player(host.uid)["state"] == "alive" and
             p.player(ally.uid)["rescues"] == 1 and p.player(ally.uid)["needles"] == 0)
    host.page.keyboard.press("t")
    wait_for("SECOND_CALL", lambda p: p.player(host.uid).get("combo_ticks", 0) > 0)
    ally.skill("t")
    wait_for("SECOND_CAST", lambda p: all(p.player(q.uid).get("shield_ticks", 0) > 0 for q in (host, ally)))
    wait_for("SHIELDS_EXPIRED", lambda p: all(not p.player(q.uid).get("shield_ticks") for q in (host, ally)))
    host.tap((1755, 855))
    ally.tap((1755, 855))
    wait_for("SECOND_BOTH_TRAPPED", lambda p: all(p.player(q.uid)["state"] == "trapped" for q in (host, ally)))
    wait_for("SECOND_FINISHED", lambda p: p.latest.get("phase") == "finished")
    assert len({p.latest["tick"] for p in peers}) == 1
    for i, p in enumerate(peers):
        assert p.latest["winner_team"] == 2 and all(p.player(q.uid)["state"] == "dead" for q in (host, ally))
        assert p.player(host.uid)["combo_used"] and p.player(ally.uid)["combo_used"]
        assert not p.errors and "resign" not in p.actions
        p.shot(f"06-result-{i+1}")
    assert downloads == [len(p.archives) for p in peers]
    third = host.room("rematch", CONFIRM)
    assert third["round"] == 3 and third["jade_wins"] == third["red_wins"] == 1
    host.shot("07-score")
    with host.page.expect_response(lambda r: r.url.endswith("/rooms/status") and r.status == 404):
        peers[1].tap((1050, 855))
    data["rematch"] = dict(tick=host.latest["tick"], winner=2, score=[1, 1], rescues=1, combo=True,
                           frames=[p.frames-f for p, f in zip(peers, data["frames"])],
                           actions=[p.actions[len(a):] for p, a in zip(peers, data["actions"])],
                           first_zip_requests=downloads, additional_zip_requests=0, third_round_declined=True)
    (OUT / "match.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    print("FOUR_WEBGL_OK", data, flush=True)


def main(port, drop):
    OUT.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("LH_BROWSER", "chrome"), headless=True)
        peers = [Peer(browser) for _ in range(3)] + [(UnityGuest if MIXED else Peer)(browser)]
        try:
            play(peers, f"http://127.0.0.1:{port}/", drop)
        except Exception:
            for i,p in enumerate(peers):
                print("peer",i+1,p.frames,p.errors[:2],p.actions[-5:])
                p.shot(f"debug-{i+1}")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
