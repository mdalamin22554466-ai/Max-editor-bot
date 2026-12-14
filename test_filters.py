import unittest

from filters import contains_word, is_allowed_url, is_flood


class FilterTests(unittest.TestCase):
    def test_words(self):
        self.assertTrue(contains_word("এটা স্ক্যাম।", ["স্ক্যাম"]))
        self.assertTrue(contains_word("CASI\u200bNO now", ["casino"]))
        self.assertFalse(contains_word("দামি", ["দাম"]))

    def test_urls(self):
        self.assertTrue(is_allowed_url("www.youtube.com/x", ["youtube.com"]))
        self.assertFalse(is_allowed_url("https://youtube.com.evil.io", ["youtube.com"]))

    def test_flood(self):
        results = [is_flood("u", now=i) for i in range(6)]
        self.assertEqual(results, [False] * 5 + [True])
