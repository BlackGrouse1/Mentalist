import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

from main import app
from search.records import investigate
from search.summary import summarize


class ReviewTests(unittest.TestCase):
    client = TestClient(app)

    def test_selection(self):
        body = dict(mode="username", value="northbyte", demo=True)
        complete = self.client.post("/review", json=body).json()
        self.assertEqual(complete["photo_pairs"], 1)
        self.assertEqual(complete["descriptions"], 3)
        self.assertIn("Разработка", complete["topics"])
        body["exclude"] = ["profiles_5"]
        trimmed = self.client.post("/review", json=body).json()
        self.assertEqual(trimmed["photo_pairs"], 0)
        self.assertNotIn("Разработка", trimmed["topics"])

    def test_pixels(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            image = Image.new("RGB", (30, 30), "blue")
            for level in (0, 9):
                image.save(root / f"{level}.png", compress_level=level)
            (root / "blank.png").write_bytes(b"")
            (root / "profiles.csv").write_text(
                "name,username,avatar\nDemo A,test,0.png\nDemo B,test,9.png\n"
                "Demo C,test,blank.png\nDemo D,test,blank.png\nDemo E,test,missing.png",
                encoding="utf-8")
            graph = investigate(root, username="test")
            self.assertIn("identical_pixels", graph["edges"][0]["reasons"])
            self.assertIn("warning", graph["nodes"][-1])
            summary = summarize(graph["nodes"], graph["edges"])
            self.assertEqual(summary["photo_pairs"], 1)
            self.assertIn("разные имена", summary["notes"][0])

    @patch("webapp.analyze", return_value="test")
    @patch("webapp.records", return_value={"nodes": [], "edges": []})
    def test_analysis(self, records, analyze):
        body = dict(mode="username", value="example", model="local", exclude=["web0"],
                    matches=[dict(site="Sample", url="https://example.org", description=d)
                             for d in ("excluded", "selected")])
        self.assertEqual(self.client.post("/analysis", json=body).status_code, 200)
        nodes = analyze.call_args.args[0]["nodes"]
        self.assertEqual([n["description"] for n in nodes], ["selected"])

    def test_revision(self):
        body = dict(mode="username", value="northbyte", demo=True, revision="old")
        self.assertEqual(self.client.post("/review", json=body).status_code, 409)

    @patch("requests.Session.get")
    def test_model_list(self, get):
        get.return_value.json.return_value = {"models": [
            {"name": "local:latest"}, {"name": "remote:cloud"},
            {"name": "other", "remote_host": "https://example.org"}]}
        self.assertEqual(self.client.get("/models").json(), {"models": ["local:latest"]})

    def test_image_refs(self):
        nodes = [dict(id=str(i), image_ref="a" * 64, description="Repeated") for i in range(3)]
        result = summarize(nodes, [])
        self.assertEqual(result["photo_pairs"], 0)
        self.assertEqual(len(result["duplicates"]), 2)

    def test_shared_phrase(self):
        nodes = [dict(id="1", description="Пишу открытые учебные проекты"),
                 dict(id="2", description="Открытые учебные проекты для школы"),
                 dict(id="3", description="Пишу заметки")]
        result = summarize(nodes, [])
        self.assertEqual(result["phrases"], [{"text": "открытые учебные проекты", "ids": ["1", "2"]}])
        self.assertEqual(summarize(nodes[1:], [])["phrases"], [])
