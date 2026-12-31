"""Exercise two sandbox identities via an already-running local dev stack. No channel credentials."""
import json
import time
from urllib.parse import urlencode

from e2e_fullstack_test import MiniWSClient, http_req


def post(route, body, user=None):
    headers = {"Authorization": "Bearer " + user["token"]} if user else {}
    code, _, data = http_req("http://127.0.0.1:19480/api/v1/" + route, "POST", body, headers)
    if code != 200:
        raise RuntimeError(f"{route} failed ({code})")
    result = json.loads(data)
    if not result["ok"]:
        raise RuntimeError(f"{route} failed")
    return result


def login(name):
    user = post("auth/login", {"user_id": "local_test_" + name, "platform": "minigame_" + name,
                               "nickname": "联调测试"})
    if user["verified_channel"] is not False or user["expires_at"] <= time.time():
        raise RuntimeError("Expected local sandbox")
    return user


def connect(room_id, response):
    if response["battle_ws_url"] != "ws://127.0.0.1:19500/ws":
        raise RuntimeError("Expected local battle server")
    params = urlencode({"room_id": room_id, "ticket": response["ticket"]})
    return MiniWSClient("127.0.0.1", 19500, "/ws?" + params)


def main():
    host, guest = login("wechat"), login("douyin")
    users = {user["profile"]["user_id"] for user in (host, guest)}
    assert len(users) == 2
    expedition = {"mode": "coop_expedition", "map_id": "exploration", "affix": "treasure_drop"}
    room_id = post("rooms/create", expedition, host)["room"]["room_id"]
    room = {"room_id": room_id}
    post("rooms/join", room, guest)
    first = post("rooms/start", room, host)
    assert [t["user_id"] for t in first["member_tickets"]] == [host["profile"]["user_id"]]
    second = post("rooms/reconnect", room, guest)
    assert first["ticket"] != second["ticket"]

    a = connect(room_id, first)
    b = None
    try:
        b = connect(room_id, second)
        for client in (a, b):
            snap = client.recv_json()
            assert snap["room_id"] == room_id and snap["map_id"] == "exploration" and snap["minions"]
            assert users.issubset({p["user_id"] for p in snap["players"]})
        print("SANDBOX_PAIR_OK separate identities, individual tickets, shared expedition snapshot")
        b.close()
        time.sleep(0.25)
        b = connect(room_id, post("rooms/reconnect", room, guest))
        assert b.recv_json()["room_id"] == room_id
        a.send_json({"cmd": "place_bubble", "seq": 1})
        b.send_json({"cmd": "move", "dir": "S", "seq": 1})
        assert any(bubble["owner_id"] == host["profile"]["user_id"] for _ in range(15)
                   for bubble in (b.recv_json().get("bubbles") or []))
        print("SANDBOX_RECONNECT_OK guest sees host bubble")
        a.send_json({"cmd": "resign", "seq": 10})
        b.send_json({"cmd": "resign", "seq": 11})
        assert any(a.recv_json().get("phase") == "finished" for _ in range(30))
        print("SANDBOX_MATCH_OVER_OK")
    finally:
        a.close()
        if b is not None:
            b.close()


if __name__ == "__main__":
    main()
