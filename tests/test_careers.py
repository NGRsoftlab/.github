"""Career links stay in sync with catalog membership and both language editions."""
import unittest
from scripts import catalog as c


class CareersTests(unittest.TestCase):
    def setUp(self):
        self.rows = c.collect(c.seed())

    def test_examples_are_public(self):
        for lang in (0, 1):
            block = c.careers_block(self.rows, lang)
            self.assertEqual(block.count(c.EMPLOYER), 1)
            self.assertEqual(block.count("https://www.ngrsoftlab.ru/about"), 1)
            for name, anchor, *_ in c.CAREER_EXAMPLES:
                self.assertIn(f"{c.URL}/{name}#{anchor}", block)
            self.assertNotIn("/issues/", block)

    def test_filtered_projects(self):
        rows = c.collect([dict(r, archived=r["name"] == "Eventra") for r in c.seed()])
        self.assertNotIn("Eventra", c.careers_block(rows, 1))
        self.assertIn("ldapper", c.careers_block(rows, 1))
        self.assertNotIn("github.com", c.careers_block({}, 0))
        self.assertIn(c.EMPLOYER, c.careers_block({}, 0))

    def test_insert_and_refresh(self):
        for lang, heading in enumerate(("## Get involved", "## Как поучаствовать")):
            prefix = c.END+"\n\n<!-- activity:end -->\n\n"
            suffix = heading+"\n\nCustom footer"
            out = c.update_careers(prefix + suffix, self.rows, lang)
            self.assertEqual(out, prefix + c.careers_block(self.rows, lang) + "\n\n" + suffix)
            self.assertEqual(out, c.update_careers(out, self.rows, lang))
            self.assertNotIn("Eventra", c.update_careers(out, {}, lang))

    def test_unknown_footer_or_broken_markers(self):
        src = c.END+"\n\n## Contact\n"
        self.assertEqual(c.update_careers(src, self.rows, 0), src)
        for broken in (c.CAREERS_BEGIN, c.CAREERS_END, c.CAREERS_END+c.CAREERS_BEGIN,
                       c.CAREERS_BEGIN*2+c.CAREERS_END):
            with self.assertRaises(ValueError):
                c.update_careers(src + broken, self.rows, 1)

    def test_bilingual(self):
        en, ru = [c.update_careers((c.ROOT/"profile"/file).read_text(encoding="utf-8"), self.rows, lang)
                  for lang, file in enumerate(("README.md", "README.ru.md"))]
        text = c.embed_language(en, ru)
        self.assertEqual(text.count(c.CAREERS_BEGIN), 2)
        self.assertEqual(text.count(c.CAREERS_END), 2)
        self.assertEqual(text.count(c.EMPLOYER), 2)
        self.assertEqual(text, c.embed_language(c.update_careers(text, self.rows, 0), ru))
