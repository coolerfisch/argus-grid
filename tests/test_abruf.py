"""Offline-Tests für den Feed- und Telegram-Abruf in update_dashboard.py (requests wird ersetzt)."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import update_dashboard as ud  # noqa: E402

TG_HTML = """<html><body>
<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message js-widget_message" data-post="bnonews/9001">
<div class="tgme_widget_message_text js-message_text" dir="auto">BREAKING: Large explosion reported at port facility in the north, officials say<br/>more soon</div>
<a class="tgme_widget_message_date" href="https://t.me/bnonews/9001"><time datetime="2026-12-05T10:00:00+00:00" class="time">10:00</time></a>
</div></div>
<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message js-widget_message" data-post="bnonews/9002">
<div class="tgme_widget_message_text js-message_text" dir="auto">kurz</div>
</div></div>
</body></html>"""

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>""" + b"".join(
    f"<item><title>Meldung {i} &amp; mehr</title><link>https://ex.org/{i}</link><pubDate>Sat, 05 Dec 2026 09:00:00 GMT</pubDate></item>".encode()
    for i in range(12)) + b"</channel></rss>"


class Antwort:
    def __init__(self, status, text="", content=b"", url=""):
        self.status_code, self.text, self.content, self.url = status, text, content or text.encode(), url


class AbrufTests(unittest.TestCase):
    def test_telegram_vorschau_wird_gelesen(self):
        with mock.patch.object(ud.requests, "get", return_value=Antwort(200, TG_HTML, url="https://t.me/s/bnonews")):
            posts = ud.fetch_single_telegram_channel({"name": "BNO", "channel": "bnonews", "cat": "Eilmeldungen", "klasse": "community"})
        self.assertEqual(len(posts), 1)
        p = posts[0]
        self.assertEqual(p["link"], "https://t.me/bnonews/9001")
        self.assertEqual(p["published"], "2026-12-05T10:00:00+00:00")
        self.assertIn("more soon", p["title"])
        self.assertEqual(p["klasse"], "community")

    def test_telegram_ohne_vorschau(self):
        with mock.patch.object(ud.requests, "get", return_value=Antwort(200, "<html></html>", url="https://t.me/ukmto_official")):
            self.assertEqual(ud.fetch_single_telegram_channel({"name": "U", "channel": "ukmto_official", "cat": "x"}), [])

    def test_alle_eintraege_und_metadaten(self):
        quelle = {"name": "Q", "url": "https://ex.org/rss", "cat": "Fach", "klasse": "fach", "region": "Europa",
                  "land": "DE", "sprache": "de"}
        with mock.patch.object(ud.requests, "get", return_value=Antwort(200, content=RSS)):
            arts = ud.fetch_single_feed(quelle)
        self.assertEqual(len(arts), 12)  # früher höchstens 8
        self.assertEqual(arts[0]["title"], "Meldung 0 & mehr")
        self.assertEqual((arts[0]["klasse"], arts[0]["region"], arts[0]["sprache"]), ("fach", "Europa", "de"))
        self.assertTrue(arts[0]["published"].startswith("2026-12-05T09:00:00"))

    def test_ehrlicher_user_agent_zuerst_dann_browser(self):
        aufrufe = []

        def get(url, headers=None, **kw):
            aufrufe.append(headers["User-Agent"])
            return Antwort(403) if len(aufrufe) == 1 else Antwort(200, content=RSS)
        with mock.patch.object(ud.requests, "get", side_effect=get):
            arts = ud.fetch_single_feed({"name": "Q2", "url": "https://ex.org/rss"})
        self.assertTrue(aufrufe[0].startswith("ARGUS-GRID"))
        self.assertTrue(aufrufe[1].startswith("Mozilla"))
        self.assertEqual(len(arts), 12)

    def test_429_wird_nicht_wiederholt(self):
        aufrufe = []

        def get(url, headers=None, **kw):
            aufrufe.append(1)
            return Antwort(429)
        with mock.patch.object(ud.requests, "get", side_effect=get):
            self.assertEqual(ud.fetch_single_feed({"name": "Q3", "url": "https://ex.org/rss"}), [])
        self.assertEqual(len(aufrufe), 1)
        self.assertEqual(ud.feed_fehler["Q3"], "HTTP 429")


if __name__ == "__main__":
    unittest.main()
