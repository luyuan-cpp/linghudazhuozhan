#!/usr/bin/env python3
"""Fullstack sandbox E2E verification for 《灵葫大作战》 (zero third-party pip deps).

Stages verified against real compiled Go binaries (lh-lobby + lh-battle) with production startup checks and sandbox accounts:
  1. Production weak-secret startup rejection (both lh-battle & lh-lobby must refuse weak/dev secret)
  2. CORS preflight (OPTIONS -> 204) & unauthenticated 401 protection
  3. Fair-Play catalog hard invariants (0-P2W, 0-gacha, 0-stamina, 0-forced-daily, never-expiring pass, 4 identical-stat heroes)
  4. Multi-platform login (PC Steam + WeChat MiniGame), cloud save 409 conflict guard & cosmetic equip
  5. Conscientious monetization: 0-P2W bubble/resonance purchase, receipt idempotency, Steam-style 85% bundle completion,
     friend gifting, forced-interstitial 403 block, Permanent Ad-Free Card auto-skipping voluntary rewarded ad,
     never-expiring Travel Pass unlock/claim & 4-week rolling returnee reservoir
  6. 1-player solo instant-start (classic_pvp + chain_fire affix) over real RFC 6455 WebSocket
  7. 2-player co-op expedition room with shared Team Festive Visual Resonance & host-shared DLC,
     real WebSocket commands (move, place_bubble, trigger_switch), HMAC ticket reconnect, and match finish
  8. Signed HMAC settlement callback + duplicate idempotency + server restart atomic state persistence
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRET = "prod-linghudazhuozhan-e2e-strong-secret-20261208"


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def http_req(url: str, method: str = "GET", body: dict | None = None, headers: dict | None = None) -> tuple[int, dict, str]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    hdrs = {"Content-Type": "application/json"} if body is not None else {}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")


def wait_health(url: str, timeout_s: float = 10.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            code, _, _ = http_req(url)
            if code == 200:
                return
        except Exception:
            pass
        time.sleep(0.15)
    raise RuntimeError(f"Service did not become healthy: {url}")


class MiniWSClient:
    """Minimal RFC 6455 WebSocket client using Python stdlib sockets only."""

    def __init__(self, host: str, port: int, path_and_query: str) -> None:
        self.sock = socket.create_connection((host, port), timeout=5)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path_and_query} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WS handshake closed early")
            buf += chunk
        header_end = buf.index(b"\r\n\r\n")
        status_line = buf[:header_end].split(b"\r\n")[0].decode("ascii", "replace")
        if "101" not in status_line:
            raise RuntimeError(f"WS upgrade failed: {status_line}")
        self.extra = buf[header_end + 4 :]

    def _recv_exact(self, n: int) -> bytes:
        while len(self.extra) < n:
            chunk = self.sock.recv(max(4096, n - len(self.extra)))
            if not chunk:
                raise EOFError("WS closed")
            self.extra += chunk
        out = self.extra[:n]
        self.extra = self.extra[n:]
        return out

    def send_json(self, obj: dict) -> None:
        payload = json.dumps(obj).encode("utf-8")
        mask = os.urandom(4)
        n = len(payload)
        hdr = bytearray([0x81])
        if n < 126:
            hdr.append(0x80 | n)
        elif n <= 65535:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", n))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", n))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(hdr) + masked)

    def recv_json(self) -> dict:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            data = self._recv_exact(length)
            if opcode == 0x1:
                return json.loads(data.decode("utf-8"))
            if opcode == 0x8:
                raise EOFError("WS close frame")

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="lh_e2e_"))
    procs: list[subprocess.Popen] = []
    try:
        battle_bin = tmp / ("lh-battle.exe" if os.name == "nt" else "lh-battle")
        lobby_bin = tmp / ("lh-lobby.exe" if os.name == "nt" else "lh-lobby")
        state_file = tmp / "lh_lobby_state.json"

        print("[Build] Compiling lh-battle and lh-lobby...")
        subprocess.run(["go", "build", "-o", str(battle_bin), "./cmd/lh-battle"], cwd=ROOT / "server-battle", check=True)
        subprocess.run(["go", "build", "-o", str(lobby_bin), "./cmd/lh-lobby"], cwd=ROOT / "server-platform" / "go" / "lh_lobby", check=True)

        # Stage 1: Weak secret rejection in production mode
        for name, exe in (("lh-battle", battle_bin), ("lh-lobby", lobby_bin)):
            bad = subprocess.run(
                [str(exe)],
                env={**os.environ, "LH_ENV": "production", "LH_SHARED_SECRET": "dev-weak"},
                capture_output=True,
                text=True,
                timeout=5,
            )
            assert bad.returncode != 0, f"{name} must reject weak secret in production"
            assert "LH_SHARED_SECRET" in bad.stderr, bad.stderr
        unsafe = subprocess.run(
            [str(lobby_bin)], env={**os.environ, "LH_ENV": "production",
                "LH_SHARED_SECRET": SECRET, "GAME_AUTH_MODE": "sandbox"},
            capture_output=True, text=True, timeout=5,
        )
        assert unsafe.returncode != 0 and "GAME_AUTH_MODE" in unsafe.stderr
        print("[PASS 1/10] Production weak-secret and sandbox identity rejection")

        battle_port = find_free_port()
        lobby_port = find_free_port()
        battle_url = f"http://127.0.0.1:{battle_port}"
        lobby_url = f"http://127.0.0.1:{lobby_port}"

        def start_servers() -> tuple[subprocess.Popen, subprocess.Popen]:
            env_base = {
                **os.environ,
                "LH_ENV": "test",
                "GAME_AUTH_MODE": "sandbox", "GAME_PAY_MODE": "sandbox", "GAME_AD_MODE": "sandbox",
                "LH_AI_LLM_REGISTRY": "",
                "LH_AI_LLM_ENDPOINT": "",
                "LH_SHARED_SECRET": SECRET,
                "LH_BATTLE_ADDR": f"127.0.0.1:{battle_port}",
                "LH_LOBBY_ADDR": f"127.0.0.1:{lobby_port}",
                "LH_BATTLE_INTERNAL_URL": battle_url,
                "LH_BATTLE_PUBLIC_WS_URL": f"ws://127.0.0.1:{battle_port}",
                "LH_PUBLIC_SELF_URL": lobby_url,
                "LH_STATE_FILE": str(state_file),
            }
            pb = subprocess.Popen([str(battle_bin)], env=env_base, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            pl = subprocess.Popen([str(lobby_bin)], env=env_base, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            procs.extend([pb, pl])
            wait_health(battle_url + "/healthz")
            wait_health(lobby_url + "/healthz")
            return pb, pl

        pb, pl = start_servers()

        # Stage 2: CORS preflight & unauthenticated 401
        code, hdrs, _ = http_req(lobby_url + "/api/v1/catalog", method="OPTIONS")
        assert code == 204 and hdrs.get("Access-Control-Allow-Origin") == "*", f"CORS lobby failed: {code} {hdrs}"
        code, hdrs, _ = http_req(battle_url + "/internal/rooms/create", method="OPTIONS")
        assert code == 204 and hdrs.get("Access-Control-Allow-Origin") == "*", f"CORS battle failed: {code} {hdrs}"
        code, _, _ = http_req(lobby_url + "/api/v1/profile")
        assert code == 401, f"Expected 401 on unauth profile, got {code}"
        print("[PASS 2/10] CORS preflight (204) and unauthenticated 401 verified")

        # Stage 3: Fair-Play catalog invariants
        code, _, raw = http_req(lobby_url + "/api/v1/catalog")
        assert code == 200
        cat = json.loads(raw)
        rl = cat["redlines"]
        assert all([rl["zero_pay_to_win"], rl["zero_gacha"], rl["zero_stamina_gate"], rl["zero_forced_daily"], rl["pass_never_expires"], rl["no_forced_interstitial_ads"]])
        assert len(cat["heroes"]) == 4 and all(h["free_unlock"] and h["combat_bonus"] == 0 for h in cat["heroes"])
        assert all(it["combat_bonus"] == 0 and not it["is_gacha"] for it in cat["shop_items"])
        assert all(tp["never_expires"] and tp["combat_bonus"] == 0 for tp in cat["travel_pass"])
        print("[PASS 3/10] Fair-Play 0-P2W/0-gacha/never-expiring catalog invariants verified")

        # Stage 4: Multi-platform auth & cloud save 409 conflict
        code, _, raw = http_req(lobby_url + "/api/v1/auth/login", "POST", {"user_id": "p_steam", "nickname": "关云长", "platform": "pc_steam"})
        assert code == 200
        tok_a = json.loads(raw)["token"]
        code, _, raw = http_req(lobby_url + "/api/v1/auth/login", "POST", {"user_id": "p_wx", "nickname": "林教头", "platform": "minigame_wechat"})
        assert code == 200
        tok_b = json.loads(raw)["token"]
        auth_a = {"Authorization": "Bearer " + tok_a}
        auth_b = {"Authorization": "Bearer " + tok_b}

        code, _, _ = http_req(lobby_url + "/api/v1/profile/save", "POST", {"expected_version": 99, "selected_hero_id": "zhao_yun"}, auth_a)
        assert code == 409, f"Expected 409 cloud save conflict, got {code}"
        print("[PASS 4/10] Multi-platform auth & versioned cloud save 409 conflict verified")

        # Stage 5: Tiered conscientious monetization
        code, _, raw = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {"receipt_id": "rc_res", "item_id": "resonance_spring_wealth_hall"}, auth_a)
        assert code == 200 and json.loads(raw)["combat_bonus"] == 0
        # Receipt idempotency
        code, _, raw = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {"receipt_id": "rc_res", "item_id": "resonance_spring_wealth_hall"}, auth_a)
        assert code == 200 and json.loads(raw).get("idempotent") is True
        # Bundle completion discount (skips owned resonance)
        code, _, raw = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {"receipt_id": "rc_bnd", "bundle_id": "bundle_spring_wealth_set"}, auth_a)
        assert code == 200 and "bubble_1189" in json.loads(raw)["granted_ids"]
        # Host-shared PC DLC + friend gifting (1000 - 180 - 280 - 400 = 140 jade left; gift 120-jade outfit to p_wx)
        code, _, _ = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {"receipt_id": "rc_dlc", "item_id": "dlc_spring_expedition_pack"}, auth_a)
        assert code == 200
        code, _, _ = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {"receipt_id": "rc_gift", "item_id": "outfit_lin_chong_vermilion", "gift_to_user_id": "p_wx"}, auth_a)
        assert code == 200
        # p_wx buys bubble_1445 directly (0-P2W)
        code, _, _ = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {"receipt_id": "rc_b_bub", "item_id": "bubble_1445"}, auth_b)
        assert code == 200
        # Forced interstitial rejected (403); permanent ad-free card skips voluntary rewarded ad
        code, _, _ = http_req(lobby_url + "/api/v1/ads/reward", "POST", {"ad_type": "forced_interstitial"}, auth_b)
        assert code == 403
        code, _, _ = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {"receipt_id": "rc_adfree", "item_id": "perm_ad_free_card"}, auth_b)
        assert code == 200
        code, _, raw = http_req(lobby_url + "/api/v1/ads/reward", "POST", {"ad_type": "voluntary_rewarded"}, auth_b)
        assert code == 200 and json.loads(raw)["ad_skipped"] is True
        # Returnee reservoir & never-expiring travel pass
        code, _, raw = http_req(lobby_url + "/api/v1/reservoir/claim", "POST", {}, auth_b)
        assert code == 200 and json.loads(raw)["claimed_coins"] == 120
        code, _, raw = http_req(lobby_url + "/api/v1/pass/unlock", "POST", {}, auth_b)
        assert code == 200 and json.loads(raw)["never_expires"] is True
        # Equip cosmetics on A & B
        code, _, _ = http_req(lobby_url + "/api/v1/profile/save", "POST", {
            "expected_version": 1, "selected_hero_id": "guan_yu",
            "equipped_bubble": "bubble_1189", "equipped_resonance": "resonance_spring_wealth_hall"
        }, auth_a)
        assert code == 200
        code, _, _ = http_req(lobby_url + "/api/v1/profile/save", "POST", {
            "expected_version": 1, "selected_hero_id": "lin_chong", "equipped_bubble": "bubble_1445"
        }, auth_b)
        assert code == 200
        print("[PASS 5/10] Tiered monetization (0-P2W/bundle/gift/ad-free-skip/never-expiring pass/reservoir) verified")

        # Stage 6: 1-player solo instant start with human-like AI bot & bot_difficulty pass-through over real WebSocket
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/create", "POST", {"mode": "classic_pvp", "affix": "chain_fire", "bot_difficulty": "casual"}, auth_a)
        assert code == 200
        solo_room_obj = json.loads(raw)["room"]
        assert solo_room_obj["bot_difficulty"] == "casual"
        solo_room = solo_room_obj["room_id"]
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/start", "POST", {"room_id": solo_room}, auth_a)
        assert code == 200
        solo_start = json.loads(raw)
        assert solo_start["bot_difficulty"] == "casual"
        q = urllib.parse.urlencode({"room_id": solo_room, "ticket": solo_start["ticket"]})
        ws_solo = MiniWSClient("127.0.0.1", battle_port, f"/ws?{q}")
        snap = ws_solo.recv_json()
        assert snap["room_id"] == solo_room and snap["bot_difficulty"] == "casual" and len(snap["players"]) == 2
        bot_players = [p for p in snap["players"] if p["is_bot"]]
        assert len(bot_players) == 1 and bot_players[0]["nickname"] != "灵葫演武傀儡"
        ws_solo.send_json({"cmd": "place_bubble", "seq": 1})
        ws_solo.send_json({"cmd": "move", "dir": "E", "seq": 2})
        saw_bubble = False
        for _ in range(10):
            s = ws_solo.recv_json()
            if s.get("bubbles"):
                saw_bubble = True
                assert s["bubbles"][0]["skin_id"] == "1189"
                break
        assert saw_bubble, "Expected placed bubble with cosmetic skin 1189 in real WS snapshot"
        ws_solo.send_json({"cmd": "resign", "seq": 3})
        ws_solo.close()
        print("[PASS 6/10] 1-player solo instant-start + AI bot + real WebSocket bubble skin 1189 verified")

        # Stage 7: 2-player co-op expedition with Team Resonance + Host-Shared DLC + WS reconnect + settlement
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/create", "POST", {"mode": "coop_expedition", "affix": "treasure_drop"}, auth_a)
        assert code == 200
        coop_room = json.loads(raw)["room"]["room_id"]
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/join", "POST", {"room_id": coop_room}, auth_b)
        assert code == 200
        joined = json.loads(raw)["room"]
        assert joined["team_resonance_skin"] == "resonance_spring_wealth_hall" and joined["host_shared_dlc"] is True
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/start", "POST", {"room_id": coop_room}, auth_a)
        assert code == 200
        start_coop = json.loads(raw)
        tickets = {t["user_id"]: t["ticket"] for t in start_coop["member_tickets"]}
        assert tickets == {"p_steam": start_coop["ticket"]}, "host must not receive other members' tickets"
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/reconnect", "POST", {"room_id": coop_room}, auth_b)
        assert code == 200
        tickets["p_wx"] = json.loads(raw)["ticket"]
        assert tickets["p_wx"] != tickets["p_steam"]

        ws_a = MiniWSClient("127.0.0.1", battle_port, "/ws?" + urllib.parse.urlencode({"room_id": coop_room, "ticket": tickets["p_steam"]}))
        ws_b = MiniWSClient("127.0.0.1", battle_port, "/ws?" + urllib.parse.urlencode({"room_id": coop_room, "ticket": tickets["p_wx"]}))
        sa = ws_a.recv_json()
        assert sa["mode"] == "coop_expedition" and sa["team_resonance_skin"] == "resonance_spring_wealth_hall"
        assert len(sa["triggers"]) == 4 and sa["minions"] and sa["minions"][0]["has_secondary_coat"] is True

        # Disconnect B, request fresh HMAC reconnect ticket from platform server, and reconnect cleanly
        ws_b.close()
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/reconnect", "POST", {"room_id": coop_room}, auth_b)
        assert code == 200
        re_tk = json.loads(raw)["ticket"]
        ws_b2 = MiniWSClient("127.0.0.1", battle_port, "/ws?" + urllib.parse.urlencode({"room_id": coop_room, "ticket": re_tk}))
        sb2 = ws_b2.recv_json()
        assert sb2["room_id"] == coop_room
        # Finish match via resign so battle server fires signed HMAC settlement callback to lobby
        ws_a.send_json({"cmd": "resign", "seq": 10})
        ws_b2.send_json({"cmd": "resign", "seq": 11})
        got_over = False
        for _ in range(15):
            msg = ws_a.recv_json()
            if msg.get("type") == "match_over" or msg.get("phase") == "finished":
                got_over = True
                break
        assert got_over, "Expected match_over over WebSocket"
        ws_a.close()
        ws_b2.close()
        print("[PASS 7/10] 2-player co-op expedition, shared resonance/DLC, d48dead2 triggers/slime & WS reconnect verified")

        # Stage 8: Wait for automatic HMAC settlement callback, verify idempotency & restart atomic persistence
        time.sleep(0.5)
        code, _, raw = http_req(lobby_url + "/api/v1/profile", "GET", None, auth_a)
        prof_before = json.loads(raw)["profile"]
        assert prof_before["matches_played"] >= 2 and prof_before["pass_xp"] >= 160, f"Settlement not credited: {prof_before}"

        # Duplicate signed settlement must return idempotent=true and not double-credit
        dup_body = json.dumps({"room_id": coop_room, "mode": "coop_expedition", "players": [{"user_id": "p_steam", "pass_xp": 999}]}).encode("utf-8")
        sig = hmac.new(SECRET.encode("utf-8"), dup_body, hashlib.sha256).hexdigest()
        req = urllib.request.Request(lobby_url + "/internal/settlement", data=dup_body, headers={"Content-Type": "application/json", "X-LH-Signature": sig}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as resp:
            dup_resp = json.loads(resp.read().decode("utf-8"))
            assert dup_resp["idempotent"] is True

        # Restart servers and confirm atomic state file persisted everything cleanly
        for p in (pb, pl):
            p.terminate()
            p.wait(timeout=5)
        procs.clear()
        start_servers()
        code, _, raw = http_req(lobby_url + "/api/v1/auth/login", "POST", {"user_id": "p_steam", "platform": "pc_steam"})
        prof_after = json.loads(raw)["profile"]
        assert prof_after["pass_xp"] == prof_before["pass_xp"] and "bubble_1189" in prof_after["owned_items"]
        print("[PASS 8/10] Signed settlement callback, duplicate idempotency & atomic restart persistence verified")

        # Stage 9: Extended fair-play features (bookshelf, one-match trial, 4-in-1 choice box, OOTD 85% copy,
        # sworn pact, party pass dual-affix golden duel room, firework cap, PVE-only revive, chapter 2 Friend Pass)
        code, _, raw = http_req(lobby_url + "/api/v1/auth/login", "POST", {"user_id": "p_party_host", "nickname": "齐天大圣", "platform": "pc_steam"})
        assert code == 200
        tok_ph = json.loads(raw)["token"]
        code, _, raw = http_req(lobby_url + "/api/v1/auth/login", "POST", {"user_id": "p_party_guest", "nickname": "常山赵子龙", "platform": "minigame_wechat"})
        assert code == 200
        tok_pg = json.loads(raw)["token"]
        auth_ph = {"Authorization": "Bearer " + tok_ph}
        auth_pg = {"Authorization": "Bearer " + tok_pg}

        # one-match free trial on guest never grants permanent ownership
        code, _, raw = http_req(lobby_url + "/api/v1/wardrobe/trial", "POST", {"item_id": "companion_cloud_alpaca"}, auth_pg)
        assert code == 200 and json.loads(raw)["permanent_granted"] is False
        assert json.loads(raw)["profile"]["single_match_trial_item"] == "companion_cloud_alpaca"
        # 4-in-1 choice box + party host pass + sworn pact + mount + firework + golden scroll on host
        code, _, raw = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {
            "receipt_id": "rc_e2e_cb", "choice_box_id": "choice_spring_treasure_box", "chosen_item_id": "companion_jade_panda"
        }, auth_ph)
        assert code == 200
        for idx, iid in enumerate(("mount_golden_pumpkin_cart", "dye_vermilion_gold", "party_host_pass_30d", "pact_sworn_bond", "item_celebration_firework", "item_golden_duel_scroll")):
            code, _, _ = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {"receipt_id": f"rc_e2e_p_{idx}", "item_id": iid}, auth_ph)
            assert code == 200, f"failed buying {iid}"
        # Save host OOTD + clarity mode -> export code -> guest copies at 85% missing-only
        code, _, _ = http_req(lobby_url + "/api/v1/profile/save", "POST", {
            "expected_version": 1, "selected_hero_id": "sun_wukong",
            "equipped_companion": "companion_jade_panda", "equipped_mount_skin": "mount_golden_pumpkin_cart",
            "equipped_dye": "dye_vermilion_gold", "competitive_clarity_mode": True
        }, auth_ph)
        assert code == 200
        code, _, raw = http_req(lobby_url + "/api/v1/wardrobe/outfit_code", "POST", {}, auth_ph)
        assert code == 200
        ootd_code = json.loads(raw)["outfit_code"]
        code, _, raw = http_req(lobby_url + "/api/v1/wardrobe/copy_outfit", "POST", {"outfit_code": ootd_code, "confirm_purchase": True, "receipt_id": "rc_e2e_ootd"}, auth_pg)
        assert code == 200 and "mount_golden_pumpkin_cart" in json.loads(raw)["granted_items"]
        # Sworn bond pact (1 buyer binds both)
        code, _, _ = http_req(lobby_url + "/api/v1/social/pact", "POST", {"partner_user_id": "p_party_guest"}, auth_ph)
        assert code == 200
        # Bookshelf switch to vol2
        code, _, raw = http_req(lobby_url + "/api/v1/pass/select", "POST", {"pass_id": "pass_lantern_vol2"}, auth_ph)
        assert code == 200 and json.loads(raw)["active_pass_id"] == "pass_lantern_vol2"
        # PVP revive ad strictly blocked 403; co-op revive allowed 200
        code, _, _ = http_req(lobby_url + "/api/v1/ads/reward", "POST", {"ad_type": "voluntary_rewarded", "ad_slot": "coop_revive_once", "mode": "classic_pvp"}, auth_pg)
        assert code == 403
        code, _, _ = http_req(lobby_url + "/api/v1/ads/reward", "POST", {"ad_type": "voluntary_rewarded", "ad_slot": "coop_revive_once", "mode": "coop_expedition"}, auth_pg)
        assert code == 200
        # Dual-affix Golden Duel room + room firework + real WS snapshot verification
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/create", "POST", {
            "mode": "classic_pvp", "affix": "speed_festival", "secondary_affix": "chain_fire",
            "use_golden_scroll": True, "public_duel_title": "春节道场公开赛"
        }, auth_ph)
        assert code == 200
        duel_room = json.loads(raw)["room"]["room_id"]
        code, _, _ = http_req(lobby_url + "/api/v1/rooms/join", "POST", {"room_id": duel_room}, auth_pg)
        assert code == 200
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/firework", "POST", {"room_id": duel_room}, auth_ph)
        assert code == 200 and json.loads(raw)["gifted_members"] == 2
        code, _, raw = http_req(lobby_url + "/api/v1/rooms/start", "POST", {"room_id": duel_room}, auth_ph)
        assert code == 200
        duel_start = json.loads(raw)
        assert duel_start["secondary_affix"] == "chain_fire" and duel_start["golden_duel_active"] is True
        ws_ph = MiniWSClient("127.0.0.1", battle_port, "/ws?" + urllib.parse.urlencode({"room_id": duel_room, "ticket": duel_start["ticket"]}))
        sd = ws_ph.recv_json()
        assert sd["secondary_affix"] == "chain_fire" and sd["golden_duel_active"] is True
        assert sd["players"][0]["companion_id"] == "companion_jade_panda" and sd["players"][0]["mount_skin_id"] == "mount_golden_pumpkin_cart"
        assert sd["players"][0]["speed"] == sd["players"][1]["speed"] and sd["players"][0]["power"] == sd["players"][1]["power"]
        assert sd["players"][1]["companion_id"] == "companion_cloud_alpaca"
        code, _, raw = http_req(lobby_url + "/api/v1/profile", headers=auth_pg)
        profile = json.loads(raw)["profile"]
        assert code == 200 and not profile["single_match_trial_item"] and "companion_cloud_alpaca" not in profile["owned_items"]
        code, _, _ = http_req(lobby_url + "/api/v1/rooms/start", "POST", {"room_id": duel_room}, auth_ph)
        assert code == 409
        ws_ph.send_json({"cmd": "cast_firework", "seq": 1})
        ws_ph.send_json({"cmd": "resign", "seq": 2})
        ws_ph.close()
        print("[PASS 9/10] Extended fair-play bookshelf, one-match trial, choice box, OOTD 85% copy, pact, firework, dual-affix golden duel & 0-P2W WS verified")

        # Stage 10: Auto-cycling Season + Retro Badge, Weekend Cup 0-Stake Prediction + Champion Showcase OOTD,
        # and 15x13 Self-Verified UGC Puzzle Workshop over real WebSocket + HMAC auto-publish settlement
        code, _, raw = http_req(lobby_url + "/api/v1/season/state", "GET", None, auth_ph)
        assert code == 200
        season_st = json.loads(raw)
        assert season_st["active_season"]["never_expires"] is True and len(season_st["seasons"]) == 6
        code, _, raw = http_req(lobby_url + "/api/v1/season/retro_target", "POST", {"season_id": "s2_clockwork_kiln"}, auth_ph)
        assert code == 200 and json.loads(raw)["retro_target_season_id"] == "s2_clockwork_kiln"

        # Weekend Cup 0-stake free prediction + Champion Showcase OOTD register
        code, _, raw = http_req(lobby_url + "/api/v1/cup/state", "GET", None, auth_ph)
        assert code == 200
        cup_st = json.loads(raw)
        assert cup_st["zero_gambling"] is True and len(cup_st["matches"]) >= 3 and len(cup_st["champions"]) >= 2
        m0 = cup_st["matches"][0]
        code, _, raw = http_req(lobby_url + "/api/v1/cup/predict", "POST", {"match_id": m0["match_id"], "picked_team": m0["team_a"]}, auth_ph)
        assert code == 200 and json.loads(raw)["stake_cost"] == 0 and json.loads(raw)["gambling"] is False
        code, _, raw = http_req(lobby_url + "/api/v1/cup/showcase_register", "POST", {"tagline": "E2E冠军零数值穿搭"}, auth_ph)
        assert code == 200 and json.loads(raw)["entry"]["outfit_code"].startswith("LH1:")

        # Self-Verified UGC Puzzle Workshop: buy 0-P2W tile skin -> save draft -> non-author 403 -> author self-verify via WS -> auto-publish -> challenger clear & like
        code, _, raw = http_req(lobby_url + "/api/v1/auth/login", "POST", {"user_id": "p_maker", "nickname": "机关残局师", "platform": "pc_steam"})
        assert code == 200
        auth_mk = {"Authorization": "Bearer " + json.loads(raw)["token"]}
        code, _, _ = http_req(lobby_url + "/api/v1/shop/purchase", "POST", {"receipt_id": "rc_ws_tile", "item_id": "workshop_tile_wealth_temple"}, auth_mk)
        assert code == 200
        code, _, raw = http_req(lobby_url + "/api/v1/workshop/save", "POST", {
            "title": "一泡破双局E2E",
            "hint": "起点放泡后向下躲避即可破箱通关",
            "tile_theme": "workshop_tile_wealth_temple",
            "bubble_limit": 3,
            "crates": [{"x": 2, "y": 1}],
            "walls": [{"x": 4, "y": 2}],
        }, auth_mk)
        assert code == 200
        puz = json.loads(raw)["puzzle"]
        pid = puz["puzzle_id"]
        assert puz["status"] == "draft"

        # Non-author cannot play draft puzzle before author clears it
        code, _, _ = http_req(lobby_url + "/api/v1/workshop/play", "POST", {"puzzle_id": pid, "is_author_verify": False}, auth_pg)
        assert code == 403, f"Expected 403 on unpublished draft, got {code}"

        def clear_puzzle_over_ws(auth_hdr: dict, is_verify: bool) -> None:
            c, _, r = http_req(lobby_url + "/api/v1/workshop/play", "POST", {"puzzle_id": pid, "is_author_verify": is_verify}, auth_hdr)
            assert c == 200, f"workshop play failed: {c} {r}"
            pr = json.loads(r)
            ws_p = MiniWSClient("127.0.0.1", battle_port, "/ws?" + urllib.parse.urlencode({"room_id": pr["room_id"], "ticket": pr["ticket"]}))
            try:
                first = ws_p.recv_json()
                assert first["mode"] == "workshop_puzzle" and first["puzzle_id"] == pid
                assert first["workshop_tile_theme"] == "workshop_tile_wealth_temple" and first["bubbles_remaining"] == 3
                wall_set = {(w["x"], w["y"]) for w in first.get("walls", [])}
                assert (4, 2) in wall_set and (2, 2) not in wall_set, f"Unexpected authoritative walls: {wall_set}"
                ws_p.send_json({"cmd": "place_bubble", "seq": 1})
                ws_p.send_json({"cmd": "move", "dir": "S", "seq": 2})
                stopped = False
                won = False
                deadline = time.time() + 6.0
                while time.time() < deadline:
                    sn = ws_p.recv_json()
                    if not stopped and sn.get("players") and sn["players"][0]["y"] >= 4.2:
                        ws_p.send_json({"cmd": "stop", "seq": 3})
                        stopped = True
                    if sn.get("type") == "match_over" or sn.get("phase") == "finished":
                        assert sn.get("winner_team") == 1, f"Puzzle did not win: {sn}"
                        won = True
                        break
                assert won, "Workshop puzzle did not finish within 6s"
            finally:
                ws_p.close()

        clear_puzzle_over_ws(auth_mk, is_verify=True)
        time.sleep(0.4)
        code, _, raw = http_req(lobby_url + "/api/v1/workshop/list", "GET", None, auth_pg)
        assert code == 200
        published = [x for x in json.loads(raw)["puzzles"] if x["puzzle_id"] == pid]
        assert len(published) == 1 and published[0]["status"] == "published", f"Expected auto-published puzzle: {raw}"

        # Challenger clears published puzzle and likes it
        clear_puzzle_over_ws(auth_pg, is_verify=False)
        time.sleep(0.4)
        code, _, raw = http_req(lobby_url + "/api/v1/workshop/like", "POST", {"puzzle_id": pid}, auth_pg)
        assert code == 200 and json.loads(raw)["likes"] == 1
        print("[PASS 10/10] Auto-cycling Season Retro, 0-stake Cup + Champion Showcase, and Self-Verified UGC Workshop WS auto-publish verified")
        print("E2E_ALL_PASSED")
    finally:
        for p in procs:
            try:
                p.terminate()
                p.wait(timeout=3)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
