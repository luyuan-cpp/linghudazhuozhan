"""Isolated fixtures for the split Unity lobby and its network trace."""
import base64
import json
from pathlib import Path
import tempfile
import unittest

from build_full import packs
from verify_full import check_features, check_trace


class FullLobby(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dist = Path(tmp.name)
        self.art = self.dist / "art"
        (self.dist / "city_pack_catalog.json").write_text('{"cities":[{"startup":true,"theme":"dao_q"}]}')
        for key in ("effects/bubbles/skins/1189/00.png", "effects/fire.png", "maps/town/rock.png",
                    "characters/test/independent-run-v1/idle.png", "ui/commercial-1to1/settlement/panel.png",
                    "ui/spring-festival-v2/results/victory.png", "ui/spring-festival-v1/ornaments/lantern.png",
                    "creatures/spring-festival-boss-bump-v1/a.png", "maps/pig/wall.png"):
            target = self.art / key
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
                                               "+A8AAQUBAScY42YAAAAASUVORK5CYII="))
        self.plan = packs(self.art, self.dist)

    def test_crest_and_lobby_never_pull_other_features(self):
        info = check_features(self.dist, self.art)
        plan = json.loads(self.plan.read_bytes())
        self.assertEqual(plan["local"], ["effects/bubbles/skins/1189/00.png"])
        keys = {p["package"]["city_id"]: p["keys"] for p in plan["features"]}
        self.assertEqual(keys["crest"], ["ui/spring-festival-v2/results/victory.png"])
        self.assertNotIn("maps/pig/wall.png", self.plan.read_text("utf8"))
        path = self.dist / info["crest"]["url"]
        altered = bytearray(path.read_bytes())
        altered[-1] ^= 1
        path.write_bytes(altered)
        with self.assertRaisesRegex(ValueError, "digest"):
            check_features(self.dist, self.art)

    def test_trace_rejects_unrequested_or_repeat_downloads(self):
        packs_by_id = check_features(self.dist, self.art)
        city = dict(url="expedition.zip", bytes=99)
        full = dict(files=[dict(file="index.html", bytes=4), dict(file="Build/game.wasm.br", bytes=8)])
        lobby = [dict(path="/full/", body=4), dict(path="/full/Build/game.wasm.br", body=8)]
        expected = [packs_by_id[k] for k in ("board", "heroes", "effects", "results", "crest")]
        visits = [dict(path="/cdn/themes/" + p["url"], body=p["bytes"]) for p in
                  expected + [city, packs_by_id["monsters"]]]
        rows = lobby + visits + lobby[:1]
        self.assertEqual(check_trace(rows, full, packs_by_id, city)["classic_bytes"],
                         sum(p["bytes"] for p in expected))
        for bad in (rows + visits[:1], lobby + visits[1:] + lobby[:1], lobby[:1] + visits + lobby[:1]):
            with self.assertRaises(ValueError):
                check_trace(bad, full, packs_by_id, city)
