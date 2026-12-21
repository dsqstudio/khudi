"""The citation pass is bounded, deduplicated and independent of a live account."""
import unittest
from unittest.mock import patch
from layers.research.tools import openalex


class OpenAlex(unittest.TestCase):
    def test_expand(self):
        seed = {"id": "https://openalex.org/W1", "doi": "https://doi.org/10.1234/x",
                "referenced_works": ["https://openalex.org/W2"]}
        ref = {"id": "W2", "doi": "https://doi.org/10.1234/ref"}
        duplicate = dict(ref, id="W3")
        recent = {"id": "W4", "doi": None}
        with patch.object(openalex, "get", side_effect=[seed, {"results": [ref]}, {"results": [duplicate, recent]}]) as get:
            result = openalex.expand("10.1234/X")
        self.assertEqual(get.call_args_list[1].kwargs["filter"], "openalex:W2")
        self.assertEqual(get.call_args_list[2].kwargs["filter"], "cites:W1")
        self.assertEqual(result["recent_citing_works"], [recent])

    def test_invalid_input_is_local_and_mismatch_stops_expansion(self):
        with patch.object(openalex, "get", return_value={"id": "W1", "doi": "wrong"}) as request:
            with self.assertRaises(ValueError):
                openalex.expand("private text")
            request.assert_not_called()
            with self.assertRaises(ValueError):
                openalex.expand("10.1234/test")
            self.assertEqual(request.call_count, 1)
