import unittest
from unittest.mock import patch

import requests

from main import SearchRequest, search, sites
from search.profiles import catalog


def respond(request, **kwargs):
    response = requests.Response()
    response.status_code = 200
    response.url = request.url
    response._content = b"<title>Test profile</title>"
    return response


class SearchTests(unittest.TestCase):
    @patch("requests.sessions.Session.send", side_effect=respond)
    def test_catalog(self, send):
        result = search(SearchRequest(username="@example_user"))
        self.assertEqual(result["total"], len(catalog()))
        self.assertEqual(result["match_count"], len(result["matches"]))
        self.assertIn("Telegram", result["checked"])
        self.assertEqual({s["site"] for s in sites()["sites"]}, set(catalog()))
        self.assertIn({"site": "Telegram", "url": "https://t.me/example_user"},
                      result["matches"])

    @patch("requests.sessions.Session.send")
    def test_missing_and_timeout(self, send):
        response = requests.Response()
        response.status_code = 200
        response.url = "https://t.me/example_user"
        response._content = b"<title>Telegram Messenger</title>"
        send.side_effect = [response, requests.Timeout()]
        with patch("search.profiles.catalog", side_effect=lambda: {"Telegram": catalog()["Telegram"]}):
            body = SearchRequest(username="example_user")
            self.assertEqual(search(body)["matches"], [])
            self.assertEqual(search(body)["errors"][0]["site"], "Telegram")

    def test_invalid(self):
        with self.assertRaises(ValueError):
            SearchRequest(username="../example")
