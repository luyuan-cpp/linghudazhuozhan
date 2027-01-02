"""Exercise the real lobby and battle handlers in isolated, loopback-only Go tests."""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
from urllib.request import urlopen

from verify_webgl import ROOT, server


SERVICES = (("server-battle", "server", 19500), ("server-platform/go/lh_lobby", "lobby", 19480))


def editor_services(tmp, env, children):
    """Solo proof and friend challenge run in different rooms, using both server entry points."""
    battle = "127.0.0.1:19500"
    lobby = "127.0.0.1:19480"
    env.update(LH_ENV="test", LH_AI_LLM_REGISTRY="", LH_AI_LLM_ENDPOINT="",
               LH_SHARED_SECRET=env["LH_PARTY_TEST_SECRET"], LH_BATTLE_ADDR=battle,
               LH_LOBBY_ADDR=lobby, LH_BATTLE_INTERNAL_URL="http://" + battle,
               LH_BATTLE_PUBLIC_WS_URL="ws://" + battle, LH_PUBLIC_SELF_URL="http://" + lobby,
               LH_STATE_FILE=str(Path(tmp) / "state.json"))
    for (directory, _, _), name in zip(SERVICES, ("lh-battle", "lh-lobby")):
        binary = Path(tmp) / (name + (".exe" if os.name == "nt" else ""))
        subprocess.run(["go", "build", "-o", str(binary), "./cmd/" + name], cwd=ROOT / directory, check=True)
        children.append(subprocess.Popen([str(binary)], cwd=ROOT, env=env))


def check_publication(path):
    state = json.loads(Path(path).read_text("utf8"))
    published = {(v["rules"].get("puzzle_id"), v["rules"].get("revision"))
                 for k, v in state["challenges"].items() if len(k) == 6 and k.isdigit()}
    for p in state["puzzles"]:
        if (p["status"] == "published" and p["clears"] >= 2 and p["plays"] >= 2
                and len(set(p["cleared_by"])) >= 2 and p["author_user_id"] in p["cleared_by"]
                and (p["puzzle_id"], p["spec_revision"]) in published):
            print("PERSISTED_EDITOR_OK", p["spec_revision"], "unique clears", p["clears"])
            return
    raise AssertionError("Missing published revision with two distinct clears in the platform save")


def run(mini, web_port, minutes, four=False, unity_guest=False, challenges=False, editor=False):
    for _, _, port in SERVICES:
        with socket.socket() as check:
            check.bind(("127.0.0.1", port))
    with tempfile.TemporaryDirectory(prefix="lh-party-") as tmp:
        marker = Path(tmp) / "running"
        marker.touch()
        env = dict(os.environ, LH_PARTY_FOUR="1" if four else "0", LH_PARTY_TEST_MARKER=str(marker), LH_PARTY_TEST_SECRET=secrets.token_urlsafe(32),
                   GAME_AUTH_MODE="sandbox", GAME_PAY_MODE="sandbox", GAME_AD_MODE="sandbox")
        children = []
        try:
            if editor:
                editor_services(tmp, env, children)
            else:
                for directory, package, _ in SERVICES:
                    children.append(subprocess.Popen(
                        ["go", "-C", directory, "test", "./internal/" + package, "-run", "^TestLiveParty$",
                         "-count=1", "-timeout", f"{minutes + 5}m", "-v"], cwd=ROOT, env=env))
            deadline = time.monotonic() + 90
            for _, _, port in SERVICES:
                while time.monotonic() < deadline:
                    if any(p.poll() is not None for p in children):
                        raise RuntimeError("Go test exited before the live pair could connect")
                    try:
                        with urlopen(f"http://127.0.0.1:{port}/healthz", timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(.25)
                else:
                    raise TimeoutError(f"Loopback service {port} not ready")
            if four or challenges or editor:
                with server(ROOT / "client/Builds/WebGL", full=ROOT / "client/Builds/WebGLFull") as httpd:
                    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                    thread.start()
                    try:
                        script = ("tools/probe_editor.py" if editor else
                                  "tools/probe_challenges.py" if challenges else "tools/probe_squad.py")
                        args = [sys.executable, script, str(httpd.server_port), str(marker) + ".drop"]
                        if unity_guest:
                            args.append("--unity-guest")
                        subprocess.run(args, cwd=ROOT, check=True, timeout=480 if challenges or editor else 240)
                    finally:
                        httpd.shutdown()
                        thread.join()
            else:
                subprocess.run([sys.executable, "tools/probe_minigame_party.py"], cwd=ROOT, check=True, timeout=90)
            if editor:
                check_publication(env["LH_STATE_FILE"])
            if mini:
                subprocess.run(["node", "tools/test_mini_runtime.cjs", "--live"], cwd=ROOT, check=True, timeout=180)
            if web_port:
                builds = ROOT / "client/Builds"
                with server(builds / "WebGL", web_port, full=builds / "WebGLFull") as httpd:
                    print(f"Testing for {minutes} min · http://127.0.0.1:{web_port}/ and "
                          f"http://localhost:{web_port}/", flush=True)
                    httpd.timeout = 1
                    stop = time.monotonic() + minutes * 60
                    while time.monotonic() < stop:
                        if any(p.poll() is not None for p in children):
                            raise RuntimeError("Live service stopped")
                        httpd.handle_request()
        finally:
            marker.unlink(missing_ok=True)
            if editor:
                for p in children:
                    if p.poll() is None:
                        p.terminate()
                    p.wait(timeout=15)
                results = []
            else:
                results = [p.wait(timeout=110) for p in children]
        if any(results):
            raise RuntimeError(f"Live acceptance checks failed {results}")
    print("LIVE_PARTY_OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unity-guest", action="store_true", help="Run 2v2 with a full Unity WebGL guest and three town clients")
    parser.add_argument("--editor", action="store_true", help="Create, verify and share a custom board across two clients")
    parser.add_argument("--challenges", action="store_true", help="Test templates, two humans versus two bots and shared puzzles")
    parser.add_argument("--four", action="store_true", help="Play two consecutive 2v2 matches in four isolated WebGL clients")
    parser.add_argument("--mini", action="store_true", help="Also drive both generated mini game previews")
    parser.add_argument("--web-port", type=int, help="Serve built WebGL during a timed manual test")
    parser.add_argument("--minutes", type=int, default=15)
    args = parser.parse_args()
    if not 1 <= args.minutes <= 60 or (args.web_port is not None and not 1 <= args.web_port <= 65535):
        parser.error("Specify 1 to 60 minutes and a valid port")
    run(args.mini, args.web_port, args.minutes, (args.four or args.unity_guest) and not (args.challenges or args.editor),
        args.unity_guest, args.challenges, args.editor)
