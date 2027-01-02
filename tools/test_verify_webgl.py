from pathlib import Path
import tempfile
import unittest
import threading
import urllib.error
import urllib.request

from verify_webgl import LIMIT, server, verify
from probe_webgl_cold import check


class WebGLDistribution(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        folder = self.root / "Build"
        folder.mkdir()
        names = ["demo.loader.js", "demo.framework.js.br", "demo.data.br", "demo.wasm.br"]
        for name in names:
            (folder / name).write_bytes(b"123")
        (self.root / "index.html").write_text(",".join(names), encoding="utf-8")

    def test_all_files_count_even_when_data_small(self):
        result = verify(self.root)
        self.assertTrue(result["under_limit"])
        self.assertEqual(len(result["files"]), 5)
        (self.root / "large.asset").write_bytes(b"x" * LIMIT)
        self.assertFalse(verify(self.root)["under_limit"])

    def test_city_cdn_is_separate_and_allowlisted(self):
        cdn = self.root / "city-fixture"
        sha = "a" * 64
        (cdn / sha).mkdir(parents=True)
        name = f"{sha}/pack_dao_q_city_exploration.zip"
        (cdn / name).write_bytes(b"only-on-demand")
        feature = f"{sha}/pack_dao_q_feature_board.zip"
        (cdn / feature).write_bytes(b"battle")
        (cdn / "web_features.json").write_text("{}")
        (cdn / "city_pack_catalog.json").write_text("{}")
        (cdn / "private.txt").write_bytes(b"private")
        with server(self.root / "Build", cdn=cdn) as httpd:
            worker = threading.Thread(target=httpd.serve_forever, daemon=True)
            worker.start()
            try:
                url = f"http://127.0.0.1:{httpd.server_port}/cdn/themes/"
                with urllib.request.urlopen(url + name, timeout=3) as reply:
                    self.assertEqual(reply.read(), b"only-on-demand")
                    self.assertEqual(reply.headers["Content-Length"], "14")
                with urllib.request.urlopen(url + feature, timeout=3) as reply:
                    self.assertEqual(reply.read(), b"battle")
                with urllib.request.urlopen(url + "city_pack_catalog.json", timeout=3) as reply:
                    self.assertEqual(reply.read(), b"{}")
                for rel in ("", sha + "/", "private.txt", "web_features.json", "%2e%2e/index.html",
                            name.replace("exploration", "pig"), sha + "/pack_theme_dao_q.zip"):
                    with self.assertRaises(urllib.error.HTTPError) as exc:
                        urllib.request.urlopen(url + rel, timeout=3)
                    exc.exception.close()
                    self.assertEqual(exc.exception.code, 404)
            finally:
                httpd.shutdown()
                worker.join()

    def test_full_player_is_optional_and_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            full = Path(tmp)
            (full / "index.html").write_bytes(b"optional")
            (full / "full.wasm.br").write_bytes(b"compressed")
            with server(self.root, full=full) as httpd:
                worker = threading.Thread(target=httpd.serve_forever, daemon=True)
                worker.start()
                try:
                    origin = f"http://127.0.0.1:{httpd.server_port}"
                    with urllib.request.urlopen(origin + "/full/", timeout=3) as reply:
                        self.assertEqual(reply.read(), b"optional")
                    with urllib.request.urlopen(origin + "/full/full.wasm.br", timeout=3) as reply:
                        self.assertEqual(reply.headers["Content-Encoding"], "br")
                        self.assertEqual(reply.headers["Content-Type"], "application/wasm")
                        etag = reply.headers["ETag"]
                        self.assertTrue(etag)
                    req = urllib.request.Request(origin + "/full/full.wasm.br", headers={"If-None-Match": etag})
                    with self.assertRaises(urllib.error.HTTPError) as unchanged:
                        urllib.request.urlopen(req, timeout=3)
                    with unchanged.exception as reply:
                        self.assertEqual(reply.code, 304)
                        self.assertEqual(reply.read(), b"")
                    (full / "full.wasm.br").write_bytes(b"changed")
                    with urllib.request.urlopen(req, timeout=3) as reply:
                        self.assertEqual(reply.read(), b"changed")
                    with self.assertRaises(urllib.error.HTTPError) as exc:
                        urllib.request.urlopen(origin + "/full/%2e%2e/index.html", timeout=3)
                    exc.exception.close()
                    self.assertEqual(exc.exception.code, 404)
                finally:
                    httpd.shutdown()
                    worker.join()
            self.assertEqual(len(verify(self.root)["files"]), 5)

    def test_town_rejects_missing_asset_and_bundled_city(self):
        (self.root / "town.json").write_text('{"art":{"town":"image.webp"},"sounds":{}}')
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            verify(self.root)
        for name in ("town.woff2", "town.js", "view.js", "cities.js", "online.js", "image.webp"):
            (self.root / name).write_bytes(b"test")
        self.assertTrue(verify(self.root)["under_limit"])
        # The previous release is checked before it can be archived during publication.
        index = self.root / "index.html"
        index.write_text(index.read_text() + "url('town.woff')")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            verify(self.root)
        (self.root / "town.woff2").rename(self.root / "town.woff")
        self.assertTrue(verify(self.root)["under_limit"])
        (self.root / "pig.zip").write_bytes(b"city")
        with self.assertRaisesRegex(ValueError, "remote city"):
            verify(self.root)

    def test_browser_probe_counts_duplicate_bodies_and_unrequested_cities(self):
        audit = verify(self.root)
        rows = [dict(path="/" if f["file"] == "index.html" else "/" + f["file"], body=f["bytes"])
                for f in audit["files"]]
        self.assertEqual(check(rows[::-1], audit)["body_bytes"], audit["distribution_bytes"])
        for bad in (rows[1:], rows + [rows[0]], rows + [dict(path="/cdn/themes/pig.zip", body=13)],
                    rows + [dict(path="/full/", body=15)]):
            with self.assertRaisesRegex(ValueError, "unexpected"):
                check(bad, audit)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            check(rows, {**audit, "limit_bytes": 1})

    def test_broken_export(self):
        (self.root / "Build/demo.wasm.br").unlink()
        with self.assertRaisesRegex(ValueError, "wasm"):
            verify(self.root)


if __name__ == "__main__":
    unittest.main()
