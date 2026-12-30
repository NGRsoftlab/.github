import unittest
from scripts import catalog as c


class ProfileGuides(unittest.TestCase):
    def test_links_in_both_languages(self):
        rows = c.collect(c.seed())
        for lang in (0, 1):
            links = "\n".join(c.task_links(rows, lang))
            for group in c.GUIDES:
                for name, anchor, en, ru in group:
                    self.assertIn(f"[{(en, ru)[lang]}]({c.URL}/{name}#{anchor})", links)
            self.assertEqual(links.count("]("), 6)

    def test_archived_and_renamed(self):
        sample = c.seed()
        for repo in sample:
            if repo["name"] == "Eventra":
                repo["archived"] = True
            if repo["name"] == "FileStorm":
                repo["name"] = "ExampleFiles"
        block = c.render(c.collect(sample), 1)
        self.assertNotIn("/Eventra#", block)
        self.assertNotIn("/FileStorm#", block)
        self.assertIn("/ExampleFiles)", block)
        self.assertIn("/mailer#bulk-send", block)

    def test_one_column_and_no_matches(self):
        one = c.collect([dict(c.seed()[0], name="mailer")])
        self.assertIn("bulk-send", "\n".join(c.task_links(one, 0)))
        self.assertNotIn("|", "\n".join(c.task_links(one, 0)))
        other = c.collect([dict(c.seed()[0], name="NewProject")])
        self.assertEqual(c.task_links(other, 1), [])
        self.assertIn("/NewProject)", c.render(other, 1))

    def test_repeat_and_preserve_both_languages(self):
        rows = c.collect(c.seed())
        en, ru = [(c.ROOT/"profile"/file).read_text(encoding="utf-8")
                  for file in ("README.md", "README.ru.md")]
        ru = c.replace(ru, c.render(rows, 1))
        en = c.embed_language(c.replace(en, c.render(rows, 0)), ru)
        # Check each localized task link once. Careers can cite the same section.
        for group in c.GUIDES:
            for name, anchor, label_en, label_ru in group:
                for label in (label_en, label_ru):
                    self.assertEqual(en.count(f"[{label}]({c.URL}/{name}#{anchor})"), 1)
        self.assertEqual(en, c.embed_language(c.replace(en, c.render(rows, 0)), ru))
