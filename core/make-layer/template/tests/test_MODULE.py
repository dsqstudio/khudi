"""Run with: python3 -m unittest discover -s tests"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import {{module}} as tool  # noqa: E402


class TestTool(unittest.TestCase):
    def test_counts(self) -> None:
        self.assertEqual(tool.summarise("# Title\ntwo words\n"), {"headings": 1, "words": 4})

    def test_writes_only_with_go(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            src, out = Path(tmp) / "in.md", Path(tmp) / "out.json"
            src.write_text("# Title\n", encoding="utf-8")
            self.assertEqual(tool.main([str(src), "--output", str(out)]), 0)
            self.assertFalse(out.exists())
            self.assertEqual(tool.main([str(src), "--go", "--output", str(out)]), 0)
            self.assertTrue(out.exists())


if __name__ == "__main__":
    unittest.main()
