"""Offline checks for the catalog task picker. No requests are made."""
import unittest
from scripts import catalog as c


class NavigatorTests(unittest.TestCase):
    def test_curated_links(self):
        for lang in (0, 1):
            block = c.render(c.collect(c.seed()),lang)
            for name,meta in c.PROJECTS.items():
                guide=meta.get("guide")
                if not guide:
                    continue
                target=c.guide_link(name,meta,lang)
                self.assertIn(f"/{name}#{guide['anchor']})",target)
                self.assertIn(guide[("en","ru")[lang]],target)
                self.assertEqual(block.count(target),1)
            self.assertEqual(block.count("<details>"),block.count("</details>"))

    def test_empty_groups_and_new_tools(self):
        only = dict(c.seed()[0], name="Astra-future-image", language=None)
        text=c.render(c.collect([only]),1)
        self.assertIn("Другие образы",text)
        self.assertNotIn("Среды сборки",text)
        self.assertIn("/Astra-future-image)",text)
        self.assertNotIn("/Astra-future-image#",text)
        self.assertEqual(text.count("<summary>"),1)
        self.assertNotIn("· —",text)

    def test_visibility_renames_and_case(self):
        def new(name,**kw):
            return {**c.seed()[0],"name":name,**kw}
        rows=c.collect([new("MAILER"),new("Eventra",archived=True),new("ldapper",fork=True),
                        new("FileStormNew"),new("rexec",private=True)])
        for lang in (0,1):
            text=c.render(rows,lang)
            self.assertIn("/MAILER#attachments",text)
            self.assertNotIn("/Eventra",text)
            self.assertNotIn("/ldapper",text)
            self.assertNotIn("/rexec",text)
            self.assertNotIn("/FileStormNew#",text)

    def test_untrusted_anchor(self):
        for anchor in ("", "a#bad","a)b","https://example.com","bad\nlink"):
            with self.assertRaises(ValueError):
                c.guide_link("Test",dict(guide=dict(anchor=anchor,en="demo")),0)

    def test_astra_choices(self):
        rows=c.collect(c.seed())
        for lang in (0,1):
            text=c.render(rows,lang)
            for section, label in c.ASTRA_SECTIONS.items():
                if any(x.get("section")==section for x in c.PROJECTS.values()):
                    self.assertEqual(text.count("**"+label[lang]+"**"),1)
