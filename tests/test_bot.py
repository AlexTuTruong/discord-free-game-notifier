import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import requests

import main
from utils import scraper, webhook

FEED = b"""<rss><channel>
<item><title>Demo</title><link>https://gg.deals/freebie/demo/</link>
<pubDate>Tue, 22 Dec 2026 23:30:00 -0500</pubDate>
<description><![CDATA[<img src="https://img.gg.deals/game.jpg"><p>Try it!</p>]]></description>
</item>
<item><title>Game</title><link>https://gg.deals/freebie/game/</link>
<pubDate>Wed, 23 Dec 2026 01:00:00 +0000</pubDate></item>
</channel></rss>"""


class BotTests(unittest.TestCase):
    def test_parse(self):
        demo, game = scraper.parse_feed(FEED)
        self.assertEqual(demo["timestamp"], "2026-12-23T04:30:00+00:00")
        self.assertEqual(demo["sub_text"], "Try it!")
        self.assertEqual(demo["image_url"], "https://img.gg.deals/game.jpg")
        self.assertIsNone(game["image_url"])

    def test_bad_feed(self):
        for content in (b"<html/>", b"broken", FEED.replace(b"pubDate", b"missing")):
            with self.assertRaises(ValueError):
                scraper.parse_feed(content)

    @patch("utils.scraper.requests.get")
    def test_fetch_failure(self, get):
        get.side_effect = requests.Timeout()
        with self.assertRaises(RuntimeError):
            scraper.get_articles()
        get.side_effect = None
        get.return_value.raise_for_status.side_effect = requests.HTTPError("403")
        with self.assertRaisesRegex(RuntimeError, "403"):
            scraper.get_articles()

    @patch.dict(os.environ, WEBHOOK_URL="https://example.invalid/secret")
    @patch("main.time.sleep")
    @patch("main.datetime")
    @patch("utils.scraper.requests.get")
    @patch("utils.webhook.requests.post")
    def test_daily_delivery(self, post, get, clock, sleep):
        get.return_value.content = FEED
        post.return_value.status_code = 204
        clock.now.return_value = datetime(2026, 12, 24, tzinfo=timezone.utc)
        main.check_and_notify()
        clock.now.return_value = datetime(2026, 12, 23, tzinfo=timezone.utc)
        main.check_and_notify(dry_run=True)
        post.assert_not_called()
        get.return_value.content = FEED.replace(b"</channel></rss>", FEED.split(b"<channel>")[1])
        main.check_and_notify()
        first, second = [call.kwargs["json"] for call in post.call_args_list]
        self.assertIn("@everyone", first["content"])
        self.assertNotIn("content", second)
        self.assertNotIn("image", second["embeds"][0])

    @patch.dict(os.environ, WEBHOOK_URL="https://example.invalid/secret")
    @patch("utils.webhook.requests.post")
    def test_webhook_failure(self, post):
        article = scraper.parse_feed(FEED)[0]
        post.return_value.status_code = 429
        with self.assertRaisesRegex(RuntimeError, "429"):
            webhook.send_embed(article)
        post.side_effect = requests.Timeout("secret")
        with self.assertRaises(RuntimeError) as error:
            webhook.send_embed(article)
        self.assertNotIn("secret", str(error.exception))
