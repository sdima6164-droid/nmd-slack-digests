import datetime as dt
import ssl
import unittest
from unittest import mock

from src.digests import (
    DigestItem,
    build_ideas_message,
    fetch_url,
    filter_items,
    format_items,
    parse_rss,
    pick_daily_ideas,
    score_item,
    truncate_for_discord,
)


SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Sample Feed</title>
    <item>
      <title>AI agents for production engineering</title>
      <link>https://example.com/agents</link>
      <description>Practical evals and workflows.</description>
      <pubDate>Fri, 15 May 2026 08:00:00 GMT</pubDate>
    </item>
  </channel>
</rss>
"""


class DigestTests(unittest.TestCase):
    def test_parse_rss_extracts_items(self):
        items = parse_rss(SAMPLE_RSS, "Sample")

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "AI agents for production engineering")
        self.assertEqual(items[0].url, "https://example.com/agents")
        self.assertEqual(items[0].source, "Sample")

    def test_score_item_rewards_keywords(self):
        item = DigestItem(
            title="New AI agent eval workflow",
            url="https://example.com",
            source="Source",
            published=None,
            summary="Production coding agents and RAG testing.",
        )

        score = score_item(item, ["ai", "agent", "rag", "eval"])

        self.assertGreaterEqual(score, 4)

    def test_filter_items_requires_useful_terms_and_blocks_noise(self):
        useful = DigestItem(
            title="How to build autonomous AI agents for email and calls",
            url="https://example.com/useful",
            source="Source",
            published=None,
            summary="Production workflow for delegation and customer support.",
        )
        noisy = DigestItem(
            title="Funny AI meme compilation",
            url="https://example.com/noise",
            source="Source",
            published=None,
            summary="Entertainment only.",
        )

        result = filter_items(
            [useful, noisy],
            required_any=["agent", "automation", "email", "calls"],
            deny_keywords=["meme", "funny", "entertainment"],
        )

        self.assertEqual(result, [useful])

    def test_filter_items_removes_stale_published_items(self):
        now = dt.datetime(2026, 5, 18, 6, 0, tzinfo=dt.timezone.utc)
        fresh = DigestItem("Fresh agent update", "https://example.com/fresh", "A", now - dt.timedelta(hours=3), "")
        stale = DigestItem("Old agent update", "https://example.com/stale", "A", now - dt.timedelta(days=10), "")
        undated = DigestItem("Undated agent update", "https://example.com/undated", "A", None, "")

        result = filter_items([fresh, stale, undated], required_any=["agent"], max_age_days=3, now=now)

        self.assertEqual(result, [fresh])

    def test_format_items_uses_discord_links_and_limit(self):
        items = [
            DigestItem("First item", "https://example.com/1", "A", None, "Useful summary"),
            DigestItem("Second item", "https://example.com/2", "B", None, ""),
        ]

        message = format_items("Digest", items, "Что важно", limit=1)

        self.assertIn("*Digest*", message)
        self.assertIn("[First item](https://example.com/1)", message)
        self.assertIn("*Краткий итог:*", message)
        self.assertNotIn("Second item", message)

    def test_truncate_for_discord_keeps_message_under_limit(self):
        message = "A" * 2500

        result = truncate_for_discord(message, limit=2000)

        self.assertLessEqual(len(result), 2000)
        self.assertTrue(result.endswith("…"))

    def test_pick_daily_ideas_is_stable_for_date(self):
        ideas = [
            {"title": "A", "problem": "p", "mvp": "m", "why_now": "w", "dependencies": "d", "first_steps": ["1", "2"]},
            {"title": "B", "problem": "p", "mvp": "m", "why_now": "w", "dependencies": "d", "first_steps": ["1", "2"]},
            {"title": "C", "problem": "p", "mvp": "m", "why_now": "w", "dependencies": "d", "first_steps": ["1", "2"]},
            {"title": "D", "problem": "p", "mvp": "m", "why_now": "w", "dependencies": "d", "first_steps": ["1", "2"]},
        ]

        day = dt.date(2026, 5, 15)
        next_day = dt.date(2026, 5, 16)

        self.assertEqual(pick_daily_ideas(ideas, day, count=2), pick_daily_ideas(ideas, day, count=2))
        self.assertEqual(len(pick_daily_ideas(ideas, day, count=3)), 3)
        self.assertNotEqual(pick_daily_ideas(ideas, day, count=2), pick_daily_ideas(ideas, next_day, count=2))

    def test_build_ideas_message_contains_mvp_fields(self):
        ideas = [
            {
                "title": "Weather ops radar",
                "problem": "Too many scattered signals.",
                "mvp": "One dashboard.",
                "why_now": "Fast AI tooling.",
                "dependencies": "Weather API.",
                "first_steps": ["Define signals", "Build scraper"],
            }
        ]

        message = build_ideas_message(ideas, dt.date(2026, 5, 15))

        self.assertIn("*Weather ops radar*", message)
        self.assertIn("*MVP:* One dashboard.", message)
        self.assertIn("*Краткий итог:*", message)
        self.assertIn("Define signals", message)

    def test_fetch_url_retries_with_unverified_ssl_on_cert_failure(self):
        cert_error = ssl.SSLCertVerificationError("certificate verify failed")
        response = mock.MagicMock()
        response.__enter__.return_value.headers.get_content_charset.return_value = "utf-8"
        response.__enter__.return_value.read.return_value = b"ok"

        with mock.patch("src.digests.urllib.request.urlopen", side_effect=[cert_error, response]) as urlopen:
            result = fetch_url("https://example.com/feed.xml")

        self.assertEqual(result, "ok")
        self.assertEqual(urlopen.call_count, 2)
        self.assertIn("context", urlopen.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
