"""Offline source-package gates, with no dependency on a channel account."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_minigames as mini


class MiniGameBuild(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.shared = self.root / "shared"
        self.shared.mkdir()
        for name in mini.PACKAGES:
            folder = self.shared / name
            folder.mkdir()
            (folder / "game.js").write_bytes(b"// package")
        (self.shared / "runtime.js").write_bytes(b"// runtime")

    @patch.dict(os.environ, {}, clear=True)
    def test_release_requires_matching_channel_and_public_https(self):
        for channel, (sdk, _) in mini.CHANNELS.items():
            key = sdk.upper() + "_APP_ID"
            for app, origin in (("", ""), ("wrong12345678", "https://games.example.org"),
                                (sdk + "12345678", "http://localhost"),
                                (sdk + "12345678", "https://games.invalid"),
                                (sdk + "12345678", "https://games.example.org/path")):
                with self.subTest(channel=channel, origin=origin), patch.dict(
                        os.environ, {key: app, "LH_CLIENT_API_ORIGIN": origin}):
                    with self.assertRaises(ValueError):
                        mini.config(channel, True)

    def test_channel_projects_separate_preview_from_release(self):
        for channel, (sdk, _) in mini.CHANNELS.items():
            env = {sdk.upper() + "_APP_ID": sdk + "12345678", "LH_CLIENT_API_ORIGIN": "https://games.example.org"}
            with patch.dict(os.environ, env, clear=True):
                dest = self.root / channel
                cfg = mini.config(channel, True)
                report = mini.package(self.shared, dest, channel, cfg, True)
                game = json.loads((dest / "game.json").read_bytes())
                groups = game["subPackages" if sdk == "tt" else "subpackages"]
                self.assertEqual({g["root"] for g in groups}, {name + "/" for name in mini.PACKAGES})
                self.assertEqual(sum(report["sources_bytes"].values()), sum(f["bytes"] for f in report["files"]))
                self.assertEqual((dest / "identity.js").read_bytes(), (mini.NATIVE / "identity.js").read_bytes())
                (dest / "identity.js").write_bytes((mini.NATIVE / "preview.js").read_bytes())
                with self.assertRaisesRegex(ValueError, "Preview"):
                    mini.measure(dest, True)

    def test_reject_empty_and_oversized_packages(self):
        dest = self.root / "preview"
        mini.package(self.shared, dest, "wechat", mini.config("wechat", False), False)
        for path in [dest / "large.asset", dest / "battle/large.asset"]:
            path.write_bytes(b"x" * mini.LIMIT)
            with self.assertRaisesRegex(ValueError, "oversized"):
                mini.measure(dest, False)
            path.unlink()
        (dest / "desert/game.js").unlink()
        with self.assertRaisesRegex(ValueError, "Empty"):
            mini.measure(dest, False)
