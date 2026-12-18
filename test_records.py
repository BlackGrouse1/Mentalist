import unittest
from unittest.mock import patch

from research import ROOT, analyze, dot, investigate, render


class RecordTests(unittest.TestCase):
    def test_graph(self):
        graph = investigate(ROOT / "examples", "примеров АЛЕКСЕЙ")
        self.assertEqual(len(graph["nodes"]), 4)
        self.assertEqual(len(graph["edges"]), 6)
        self.assertIn("identical_avatar", graph["edges"][0]["reasons"])
        self.assertIn("mention:profiles_2", graph["edges"][0]["reasons"])
        self.assertIn("profiles_2 -- profiles_3", dot(graph))
        self.assertEqual(render(graph).count("<line "), 6)

    def test_filters(self):
        graph = investigate(ROOT / "examples", username="@EXAMPLE_ONE")
        self.assertEqual(len(graph["nodes"]), 1)
        for source in ("athletes", "olympiads"):
            result = investigate(ROOT / "examples", "Примеров", source=source)
            self.assertEqual(result["loaded"], [source])
            self.assertEqual(len(result["nodes"]), 1)

    @patch("llm.local.models", return_value=["test"])
    @patch("requests.Session.post")
    def test_analysis(self, post, models):
        post.return_value.json.return_value = {"response": "ok"}
        graph = investigate(ROOT / "examples", "Примеров")
        self.assertEqual(analyze(graph, "test", "Why?"), "ok")
        self.assertIn("Why?", post.call_args.kwargs["json"]["prompt"])
        self.assertNotIn("icon.svg", post.call_args.kwargs["json"]["prompt"])
