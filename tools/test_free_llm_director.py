#!/usr/bin/env python3
"""Zero-dependency verification tool for 《灵葫大作战》 dual-brain PVE AI + free LLM slow-brain director.

Usage:
  1) Offline self-check (starts a local mock OpenAI-compatible free LLM server + real lh-battle):
       python ./tools/test_free_llm_director.py

  2) Live free LLM probe (Ollama / Zhipu GLM-4-Flash / Groq / SiliconFlow / OpenRouter):
       $env:LH_AI_LLM_ENDPOINT = "http://127.0.0.1:11434/v1/chat/completions"
       $env:LH_AI_LLM_MODEL    = "qwen2.5:3b"
       python ./tools/test_free_llm_director.py --live
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import http.server
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRET = "dev-dual-brain-llm-probe-strong-secret-2026"


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def sign_hex(body: bytes) -> str:
    return hmac.new(SECRET.encode("utf-8"), body, hashlib.sha256).hexdigest()


def sign_ticket(claims: dict) -> str:
    raw = json.dumps(claims, separators=(",", ":")).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return f"{b64}.{sign_hex(b64.encode('ascii'))}"


class MockOpenAIHandler(http.server.BaseHTTPRequestHandler):
    hits = 0

    def log_message(self, format: str, *args) -> None:
        return

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        _ = self.rfile.read(length)
        MockOpenAIHandler.hits += 1
        reply = {
            "choices": [
                {
                    "message": {
                        "content": (
                            "<think>玩家正在摸索探险节奏，搭子AI优先稳住救援并提醒破招。</think>\n"
                            "```json\n"
                            '{"persona":"partner","aggression":0.72,"farm_bias":0.50,'
                            '"trap_bias":0.84,"rescue_bias":0.98,"boss_tactic":"flank_pressure",'
                            '"emote":"cheer","callout":"道友看我卡拐角封路！"}\n'
                            "```"
                        )
                    }
                }
            ]
        }
        payload = json.dumps(reply, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def ws_connect_and_read_events(port: int, room_id: str, ticket: str, max_sec: float = 5.5) -> tuple[bool, list[dict]]:
    sock = socket.create_connection(("127.0.0.1", port), timeout=5)
    try:
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        q = urllib.parse.urlencode({"room_id": room_id, "ticket": ticket})
        req = (
            f"GET /ws?{q} HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(4096)
            if not chunk:
                raise RuntimeError("WS handshake failed")
            buf += chunk
        extra = buf[buf.index(b"\r\n\r\n") + 4 :]

        def recv_exact(n: int) -> bytes:
            nonlocal extra
            while len(extra) < n:
                chunk = sock.recv(max(4096, n - len(extra)))
                if not chunk:
                    raise EOFError("WS closed")
                extra += chunk
            out, extra = extra[:n], extra[n:]
            return out

        deadline = time.time() + max_sec
        saw_callout = False
        events: list[dict] = []
        sock.settimeout(2.0)
        while time.time() < deadline:
            b1, b2 = recv_exact(2)
            opcode = b1 & 0x0F
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", recv_exact(8))[0]
            data = recv_exact(length)
            if opcode != 0x1:
                continue
            snap = json.loads(data.decode("utf-8"))
            for ev in snap.get("events", []):
                if ev not in events:
                    events.append(ev)
                if ev.get("kind") == "ai_callout":
                    saw_callout = True
            if saw_callout:
                break
        return saw_callout, events
    finally:
        sock.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Use LH_AI_LLM_ENDPOINT & LH_AI_LLM_MODEL from env")
    args = parser.parse_args()

    mock_srv = None
    endpoint = os.environ.get("LH_AI_LLM_ENDPOINT", "").strip()
    model = os.environ.get("LH_AI_LLM_MODEL", "").strip()
    api_key = os.environ.get("LH_AI_LLM_API_KEY", "").strip()

    if not args.live or not endpoint or not model:
        mock_port = find_free_port()
        mock_srv = http.server.ThreadingHTTPServer(("127.0.0.1", mock_port), MockOpenAIHandler)
        threading.Thread(target=mock_srv.serve_forever, daemon=True).start()
        endpoint = f"http://127.0.0.1:{mock_port}/v1/chat/completions"
        model = "mock-free-qwen2.5-3b"
        api_key = ""
        print(f"[Mode] Offline self-check with local mock OpenAI endpoint: {endpoint}")
    else:
        print(f"[Mode] Live free LLM probe -> endpoint={endpoint} model={model}")

    tmp = Path(tempfile.mkdtemp(prefix="lh_llm_probe_"))
    proc = None
    try:
        battle_bin = tmp / ("lh-battle.exe" if os.name == "nt" else "lh-battle")
        subprocess.run(["go", "build", "-o", str(battle_bin), "./cmd/lh-battle"], cwd=ROOT / "server-battle", check=True)

        battle_port = find_free_port()
        env = {
            **os.environ,
            "LH_ENV": "development",
            "LH_SHARED_SECRET": SECRET,
            "LH_BATTLE_ADDR": f"127.0.0.1:{battle_port}",
            "LH_AI_LLM_REGISTRY": "",
            "LH_AI_LLM_ENDPOINT": endpoint,
            "LH_AI_LLM_MODEL": model,
            "LH_AI_LLM_API_KEY": api_key,
            "LH_AI_LLM_INTERVAL_SEC": "4",
            "LH_AI_LLM_TIMEOUT_MS": "3500",
        }
        proc = subprocess.Popen([str(battle_bin)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

        # Wait for healthz
        health = {}
        deadline = time.time() + 8.0
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{battle_port}/healthz", timeout=2) as resp:
                    health = json.loads(resp.read().decode("utf-8"))
                    break
            except Exception:
                time.sleep(0.15)
        assert health.get("ok") and health.get("llm_director_enabled") is True, f"Unexpected healthz: {health}"
        print(f"[PASS 1/3] lh-battle healthy with slow-brain enabled: model={health.get('llm_model')}")

        # Create solo coop_expedition room (spawns 1 human + 1 partner AI)
        room_id = "lh_probe_coop_01"
        req_body = json.dumps({
            "room_id": room_id,
            "mode": "coop_expedition",
            "bot_difficulty": "normal",
            "players": [{"user_id": "probe_u1", "nickname": "探险道友", "hero_id": "sun_wukong", "team_id": 1}],
        }).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{battle_port}/internal/rooms/create",
            data=req_body,
            headers={"Content-Type": "application/json", "X-LH-Signature": sign_hex(req_body)},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            created = json.loads(resp.read().decode("utf-8"))
            assert created.get("ok") is True
        print(f"[PASS 2/3] Created solo coop_expedition room ({room_id}) with partner AI")

        ticket = sign_ticket({
            "room_id": room_id,
            "user_id": "probe_u1",
            "hero_id": "sun_wukong",
            "team_id": 1,
            "exp_unix": int(time.time()) + 300,
        })
        t0 = time.time()
        saw_callout, events = ws_connect_and_read_events(battle_port, room_id, ticket, max_sec=6.0)
        elapsed = time.time() - t0
        callouts = [ev for ev in events if ev.get("kind") == "ai_callout"]
        assert saw_callout and callouts, f"Did not receive ai_callout over WebSocket within {elapsed:.2f}s (events={events})"
        print(f"[PASS 3/3] Received async slow-brain ai_callout over real WS in {elapsed:.2f}s: {callouts[-1]}")
        print("DUAL_BRAIN_LLM_PROBE_PASSED")
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except Exception:
                proc.kill()
        if mock_srv is not None:
            mock_srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
