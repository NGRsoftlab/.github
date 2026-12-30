"""Offline regression checks for the profile-only public feedback links."""
import re
import unittest
from urllib.parse import parse_qs, urlsplit
from scripts import catalog as c


class FeedbackTests(unittest.TestCase):
    def test_scoped_draft_urls(self):
        for lang in (0, 1):
            block = c.feedback_block(lang)
            links = re.findall(r'\]\((https://[^)]+/issues/new\?[^)]+)\)', block)
            self.assertEqual(len(set(links)), 3)
            for url, (_, title, prompt) in zip(links, c.FEEDBACK[lang]):
                parsed = urlsplit(url)
                self.assertEqual(parsed.scheme, "https")
                self.assertEqual(parsed.netloc, "github.com")
                self.assertEqual(parsed.path, "/NGRsoftlab/.github/issues/new")
                self.assertFalse(parsed.fragment)
                self.assertLess(len(url), 2000)
                data = parse_qs(parsed.query, strict_parsing=True)
                self.assertEqual(set(data), {"title", "body"})
                self.assertEqual(data["title"], [title])
                body, = data["body"]
                self.assertIn(("Public issue", "публичной")[lang], body)
                for field in prompt.split("\n\n"):
                    self.assertIn("**" + field + "**", body)
            self.assertIn("https://github.com/orgs/NGRsoftlab/repositories", block)

    def test_roundtrip(self):
        a,b = [(c.ROOT/"profile"/f).read_text(encoding="utf-8")
               for f in ("README.md","README.ru.md")]
        ru = c.update_feedback(b, 1)
        en = c.embed_language(c.update_feedback(a, 0), ru)
        self.assertEqual(ru.count(c.FEEDBACK_BEGIN), 1)
        self.assertEqual(en.count(c.FEEDBACK_BEGIN), 2)
        self.assertEqual(ru.count("/.github/issues/new?"), 3)
        self.assertEqual(en.count("/.github/issues/new?"), 6)
        self.assertEqual(ru, c.update_feedback(ru, 1))
        self.assertEqual(en, c.embed_language(c.update_feedback(en,0),ru))
        self.assertEqual(en.count("<details"), en.count("</details>"))
        self.assertIn(c.feedback_block(0), en)
        self.assertIn(c.feedback_block(1), en)
        self.assertIn(c.feedback_block(1), ru)

    def test_custom_copy(self):
        source = c.START + "\nContent\n" + c.END + "\n\n## Get involved\n\nKeep this.\n"
        new = c.update_feedback(source, 0)
        self.assertEqual(new.split(c.END)[0], source.split(c.END)[0])
        self.assertTrue(new.endswith("\n\nKeep this.\n"))
        self.assertEqual(new, c.update_feedback(new, 0))
        changed = new.replace("Report a broken link", "Temporary text")
        self.assertEqual(c.update_feedback(changed,0), new)
        custom = source.replace("Get involved", "Contact")
        self.assertEqual(custom, c.update_feedback(custom,0))

    def test_invalid_markers(self):
        for tail in [c.FEEDBACK_BEGIN, c.FEEDBACK_END,
                     c.FEEDBACK_END+c.FEEDBACK_BEGIN,
                     c.feedback_block(0)+c.feedback_block(0)]:
            with self.assertRaises(ValueError):
                c.update_feedback(c.END+tail, 0)
