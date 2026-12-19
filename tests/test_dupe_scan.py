import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from dupe_scan import scan


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, name, data):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return target

    def test_duplicates_in_subdirectories(self):
        a = self.put("a.bin", b"sample")
        b = self.put("sub/b.bin", b"sample")
        self.put("unique.bin", b"unique")
        groups, errors = scan(self.root)
        self.assertEqual(errors, [])
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["files"], sorted([str(a), str(b)]))
        self.assertEqual(groups[0]["size_bytes"], 6)
        self.assertEqual(a.read_bytes(), b"sample")

    def test_same_size_different_content(self):
        self.put("a", b"abc")
        self.put("b", b"xyz")
        self.assertEqual(scan(self.root), ([], []))

    def test_minimum_size(self):
        self.put("a", b"abc")
        self.put("b", b"abc")
        self.assertEqual(scan(self.root, 4), ([], []))

    def test_symlinks_are_skipped(self):
        original = self.put("a", b"abc")
        try:
            (self.root / "link").symlink_to(original)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks not supported")
        self.assertEqual(scan(self.root), ([], []))

    def test_empty_files(self):
        self.put("a", b"")
        self.put("b", b"")
        groups, errors = scan(self.root)
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["size_bytes"], 0)
        self.assertEqual(errors, [])

    def test_missing_directory(self):
        with self.assertRaises(ValueError):
            scan(self.root / "missing")

    def test_json_cli(self):
        self.put("a", b"abc")
        self.put("b", b"abc")
        script = Path(__file__).resolve().parents[1] / "dupe_scan.py"
        output = subprocess.check_output(
            [sys.executable, str(script), str(self.root), "--json"], text=True
        )
        self.assertEqual(len(json.loads(output)["groups"]), 1)


if __name__ == "__main__":
    unittest.main()
