from pathlib import Path
import tempfile
import unittest

from verify_webgl import LIMIT, verify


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

    def test_broken_export(self):
        (self.root / "Build/demo.wasm.br").unlink()
        with self.assertRaisesRegex(ValueError, "wasm"):
            verify(self.root)


if __name__ == "__main__":
    unittest.main()
