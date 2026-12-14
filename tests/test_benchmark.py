"""The numbers on the front page are the numbers in benchmarks/results.jsonl."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmarks"))

import chart  # noqa: E402


class Benchmark(unittest.TestCase):
    def test_every_number_comes_from_the_results(self) -> None:
        for path, text in chart.outputs().items():
            self.assertEqual(path.read_text(encoding="utf-8"), text, msg=f"{path.name} is out of date: python3 benchmarks/chart.py")
