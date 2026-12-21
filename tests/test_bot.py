import unittest
from types import SimpleNamespace
from unittest.mock import patch

import bot


class SettingsTests(unittest.TestCase):
    def test_dry_run_requires_only_generation_credentials(self):
        settings = bot.Settings(tavily_api_key="tavily", groq_api_key="groq")
        settings.validate()

    def test_publish_mode_requires_all_x_credentials(self):
        settings = bot.Settings(tavily_api_key="tavily", groq_api_key="groq", post_to_x=True)
        with self.assertRaisesRegex(ValueError, "TWITTER_API_KEY"):
            settings.validate()

    def test_from_env_defaults_publishing_to_false(self):
        with patch.dict("os.environ", {}, clear=True), patch("bot.load_dotenv"):
            settings = bot.Settings.from_env()
        self.assertFalse(settings.post_to_x)


class FormatPostTests(unittest.TestCase):
    def test_normalizes_whitespace(self):
        self.assertEqual(bot.format_post("  Kenya\n\tAI  "), "Kenya AI")

    def test_truncates_at_word_boundary(self):
        text = "Kenya technology " * 30
        result = bot.format_post(text, max_length=42)
        self.assertLessEqual(len(result), 42)
        self.assertFalse(result.endswith("technology "[:4]))
        self.assertIn(" ", result)

    def test_counts_non_latin_characters_conservatively(self):
        result = bot.format_post("你" * 200)
        self.assertEqual(bot._weighted_length(result), 280)

    def test_counts_urls_as_x_wrapped_links(self):
        result = bot.format_post("News https://example.org " + "word " * 20, max_length=30)
        self.assertEqual(result, "News https://example.org")
        self.assertLessEqual(bot._weighted_length(result), 30)

    def test_rejects_empty_content(self):
        with self.assertRaises(ValueError):
            bot.format_post(" \n ")

    def test_rejects_nonpositive_limit(self):
        with self.assertRaises(ValueError):
            bot.format_post("hello", max_length=0)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.settings = bot.Settings(tavily_api_key="tavily", groq_api_key="groq")
        self.services = {"search": object(), "llm": object()}

    @patch("bot.summarize_for_tweet", return_value="A concise draft.")
    @patch("bot.generate_blog", return_value="A sourced article.")
    @patch("bot.search_trends", return_value=("AI in Kenya", [{"title": "Source", "url": "https://example.org", "content": "Text"}]))
    def test_dry_run_never_requires_or_calls_twitter(self, search, generate, summarize):
        result = bot.run_bot_once(self.settings, self.services)
        search.assert_called_once()
        generate.assert_called_once()
        summarize.assert_called_once()
        self.assertTrue(result["post_success"]["x"]["dry_run"])
        self.assertNotIn("twitter", self.services)

    def test_publish_post_returns_permalink(self):
        client = SimpleNamespace(
            get_me=lambda: SimpleNamespace(data=SimpleNamespace(username="example")),
            create_tweet=lambda text: SimpleNamespace(data={"id": "123"}),
        )
        result = bot.publish_post(client, "Hello")
        self.assertEqual(result["url"], "https://x.com/example/status/123")
        self.assertEqual(result["text"], "Hello")

    def test_publish_post_fails_if_no_post_id_returned(self):
        client = SimpleNamespace(
            get_me=lambda: SimpleNamespace(data=SimpleNamespace(username="example")),
            create_tweet=lambda text: SimpleNamespace(data={}),
        )
        with self.assertRaisesRegex(RuntimeError, "post ID"):
            bot.publish_post(client, "Hello")


if __name__ == "__main__":
    unittest.main()
