import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from build_theme_packs import build, ROOT


class ThemePacks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.art = Path(temp.name) / "art"
        self.out = self.art.parent / "out"
        self.cfg = json.loads((ROOT / "config/theme_build_config.json").read_text(encoding="utf-8"))
        for theme in self.cfg["themes"]:
            theme["orientations"] = ["portrait", "landscape"]
            src = self.art / "themes" / theme["id"] / "runtime"
            for key in ["ui/portrait/layout.portrait.json", "ui/landscape/layout.landscape.json",
                        "maps/town/a", "maps/desert/b", "maps/exploration/c", "maps/pig/d", "characters/e"]:
                path = src / key
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes((theme["id"] + "/" + key).encode())

    def test_reproducible_independent_switch_and_cities(self):
        self.cfg.update(default_theme="native", orientation="portrait", allow_runtime_theme_switch=False)
        themes, cities = build(self.cfg, self.art, self.out)
        self.assertEqual((themes, cities), build(self.cfg, self.art, self.out))
        self.assertFalse(themes["allow_runtime_theme_switch"])
        self.assertEqual([x["pack"] for x in cities["cities"] if x["startup"]], ["pack_native_city_main"])
        self.assertEqual(len(cities["cities"]), 12)
        for x in themes["themes"] + cities["cities"]:
            file = self.out / x["url"]
            self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), x["sha256"])
            with zipfile.ZipFile(file) as z:
                self.assertNotIn("ui/landscape/layout.landscape.json", z.namelist())
                if "city_id" in x:
                    self.assertEqual(len(z.namelist()), 1)
                    self.assertTrue(z.namelist()[0].startswith("maps/"))
                else:
                    self.assertFalse(any(name.startswith("maps/") for name in z.namelist()))

    def test_block_missing_or_unmapped_resources(self):
        bad = copy.deepcopy(self.cfg)
        bad["themes"][0]["orientations"] = []
        with self.assertRaisesRegex(ValueError, "missing"):
            build(bad, self.art, self.out)
        path = self.art / "themes/dao_q/runtime/maps/unlisted/a"
        path.parent.mkdir()
        path.write_bytes(b"x")
        with self.assertRaisesRegex(ValueError, "unmapped"):
            build(self.cfg, self.art, self.out)
