import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app
from test_search import respond


class WebTests(unittest.TestCase):
    client = TestClient(app)

    def test_frontend(self):
        for path in ("/", "/logo.png", "/ui/app.js", "/ui/style.css",
                     "/ui/files/pixelify-sans-cyrillic-600-normal.woff2"):
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get("/private/graph.html").status_code, 404)

    def test_modes(self):
        for mode, value, count in (("username", "@northbyte", 3), ("name", "Примеров", 4)):
            query = dict(mode=mode, value=value, demo=True)
            result = self.client.post("/records", json=query).json()
            self.assertEqual(len(result["nodes"]), count)
            self.assertNotIn("digest", result["nodes"][0])
            self.assertIn("identical_avatar", result["edges"][0]["reasons"])
        query["source"] = "../private"
        self.assertEqual(self.client.post("/records", json=query).status_code, 422)

    @patch("requests.sessions.Session.send")
    def test_metadata(self, send):
        from search.profiles import catalog
        response = respond(type("Request", (), {"url": "https://t.me/example_user"}))
        response._content = b'<meta property="og:description" content="Demo">'
        send.return_value = response
        with patch("search.profiles.catalog", return_value={"Telegram": catalog()["Telegram"]}):
            data = self.client.post("/search", json={"username": "example_user"}).json()
            self.assertEqual(data["matches"][0]["description"], "Demo")

    @patch("requests.sessions.Session.send")
    def test_challenge(self, send):
        from search.profiles import catalog
        response = respond(type("Request", (), {"url": "https://t.me/example_user"}))
        response._content = b"<title>Just a moment...</title>"
        send.return_value = response
        with patch("search.profiles.catalog", return_value={"Telegram": catalog()["Telegram"]}):
            data = self.client.post("/search", json={"username": "example_user"}).json()
            self.assertEqual(data["matches"], [])
            self.assertEqual(data["errors"][0]["site"], "Telegram")
