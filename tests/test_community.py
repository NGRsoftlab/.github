"""Profile-local links. No requests, token or generated files required."""
import re
import unittest
from urllib.parse import parse_qs, urlsplit
from scripts import catalog as c


BASE = "https://github.com/NGRsoftlab/.github/blob/main/profile/community/"
FILES = ("README.md", "README.ru.md")


class CommunityTests(unittest.TestCase):
    def guide(self, lang):
        return (c.ROOT/"profile"/"community"/FILES[lang]).read_text(encoding="utf-8")

    def test_languages(self):
        for lang in (0, 1):
            self.assertIn(BASE+FILES[lang], c.feedback_block(lang))
            self.assertIn(BASE+FILES[1-lang], self.guide(lang))

    def test_public_drafts(self):
        for lang in (0, 1):
            drafts = re.findall(r'\]\((https://[^)]+/issues/new\?[^)]+)\)', self.guide(lang))
            self.assertEqual(len(set(drafts)), 3)
            for url in drafts:
                parts = urlsplit(url)
                self.assertEqual(parts.netloc, "github.com")
                self.assertEqual(parts.path, "/NGRsoftlab/.github/issues/new")
                fields = parse_qs(parts.query, strict_parsing=True)
                self.assertEqual(set(fields), {"title", "body"})
                self.assertIn(("Public issue", "публичной")[lang], fields["body"][0])
                self.assertIn(url, c.feedback_block(lang), "Update the corresponding guide draft")

    def test_routing(self):
        for lang in (0, 1):
            guide = self.guide(lang)
            self.assertIn("https://www.ngrsoftlab.ru/support", guide)
            self.assertIn("https://www.ngrsoftlab.ru/contacts", guide)
            self.assertIn("Report a vulnerability", guide)
            self.assertNotIn("mailto:", guide)

    def test_embedded_guides(self):
        en, ru = [c.update_feedback((c.ROOT/"profile"/file).read_text(encoding="utf-8"), lang)
                  for lang, file in enumerate(FILES)]
        combined = c.embed_language(en, ru)
        for file in FILES:
            self.assertEqual(combined.count(BASE+file), 1)
        self.assertEqual(combined, c.embed_language(c.update_feedback(combined, 0), ru))
