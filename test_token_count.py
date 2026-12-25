import unittest
from unittest.mock import patch

import app


class TokenCountTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def count(self, text):
        return self.client.post("/token-count", json={"transcript": text})

    @patch("requests.post", side_effect=AssertionError("Unexpected provider call"))
    def test_boundary(self, post):
        for n in (0, 9999, 10000, 10001):
            with self.subTest(n=n), patch.object(app.shadow, "count_tokens", return_value=n):
                self.assertEqual(self.count("notes").get_json(),
                                 dict(input_tokens=n, limit=10000, over_limit=n > 10000))
        post.assert_not_called()

    def test_unavailable(self):
        with patch.object(app.shadow, "count_tokens", side_effect=RuntimeError):
            self.assertEqual(self.count("notes").status_code, 503)

    def test_invalid_input(self):
        self.assertEqual(self.count(None).status_code, 400)
