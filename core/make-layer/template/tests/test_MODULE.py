"""Run with: python3 -m unittest discover -s tests"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import {{module}} as tool  # noqa: E402


class TestTool(unittest.TestCase):
    def test_counts(self) -> None:
        self.assertEqual(tool.summarise("# Title\ntwo words\n"), {"headings": 1, "words": 3})

    def test_saves_only_with_go_and_in_the_private_folder(self) -> None:
        quiet = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
            src, private = Path(tmp) / "in.md", Path(tmp) / "private"
            private.mkdir()
            src.write_text("# Title\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"KHUDI_LAYER_DATA": str(private)}):
                self.assertEqual(tool.main([str(src)]), 0)
                self.assertEqual(list(private.iterdir()), [])
                self.assertEqual(tool.main([str(src), "--go"]), 0)
            self.assertTrue((private / "in.json").is_file())


if __name__ == "__main__":
    unittest.main()
