from datetime import datetime
import json
from unittest import TestCase
from scripts import catalog, seasonal as s


def instant(value):
    return datetime.fromisoformat(value + "+00:00")


class SeasonalTests(TestCase):
    def setUp(self):
        self.theme = dict(start="12-15", end="01-15", banner="tree", en="Happy New Year!", ru="С Новым годом!")
        self.cfg = dict(enabled=True, timezone="Europe/Moscow", seasons=[self.theme])
        self.source = tuple((s.ROOT / "profile" / name).read_text(encoding="utf-8")
                            for name in ("README.md", "README.ru.md"))

    def pair(self, source, theme):
        en, ru = (s.render(text, lang, theme) for lang, text in zip(("en","ru"), source))
        return catalog.embed_language(en, ru), ru

    def test_midnight_and_annual_rollover(self):
        for stamp, active in [
            ("2026-12-14T20:59:59",False), ("2026-12-14T21:00",True),
            ("2026-12-30T12:00",True), ("2026-12-31T23:59",True),
            ("2027-01-15T20:59:59",True), ("2027-01-15T21:00",False),
            ("2027-07-01T10:00",False), ("2027-12-15T09:00",True),
            ("2028-01-15T13:00",True), ("2028-01-16T13:00",False)]:
            with self.subTest(stamp=stamp):
                self.assertEqual(s.choose(self.cfg, instant(stamp)) is not None, active)

    def test_disable_and_reenable(self):
        now=instant("2026-12-24T11:00")
        self.assertIsNone(s.choose(dict(self.cfg, enabled=False), now))
        self.assertEqual(s.choose(self.cfg, now), self.theme)

    def test_one_day_and_priority(self):
        special=dict(self.theme, start="01-01", end="01-01", banner="ornaments")
        self.cfg["seasons"].insert(0, special)
        self.assertEqual(s.choose(self.cfg, instant("2027-01-01T00:00")), special)
        self.assertEqual(s.choose(self.cfg, instant("2027-01-02T00:00")), self.theme)

    def test_all_banners_and_exact_reversal(self):
        plain=self.pair(self.source, None)
        current=plain
        for name in ("snowflake","tree","ornaments"):
            theme=dict(self.theme, banner=name)
            current=self.pair(current,theme)
            self.assertEqual(current,self.pair(current,theme))
            en,ru=current
            for text in current:
                self.assertEqual(text.count("/winter/"+name+"/banner.png"),1)
                self.assertEqual(text.count(theme["ru"]),1)
            self.assertEqual(en.count(theme["en"]),1)
            self.assertNotIn(theme["en"],ru)
            self.assertEqual(en.count(s.BEGIN),2)
            self.assertEqual(ru.count(s.BEGIN),1)
            self.assertEqual(self.pair(current,None),plain)

    def test_edit_greeting(self):
        first=self.pair(self.source,self.theme)
        second=self.pair(first,dict(self.theme,ru="Привет!",en="Cheers!"))
        self.assertIn("Привет!",second[0])
        self.assertIn("Cheers!",second[0])
        self.assertNotIn(self.theme["ru"],second[1])
        self.assertNotIn(self.theme["en"],second[0])

    def test_prevent_bad_markers(self):
        en,ru=self.pair(self.source,self.theme)
        for text, key in [(ru.replace(s.END,""),"ru"),(ru+s.BEGIN,"ru"),
                          (en.replace(s.BEGIN,""),"en"),(ru.replace(s.END,"notes\n"+s.END),"ru")]:
            with self.assertRaises(ValueError):
                s.render(text,key,None)

    def test_invalid_inputs(self):
        for date in ("02-30","03-3","2026-01-01","00-00"):
            with self.assertRaises(ValueError):
                s.day(date)
        for name in ("../tree","absent-banner","abc/xyz",None):
            with self.assertRaises(ValueError):
                s.render(self.source[0],"en",dict(self.theme,banner=name))
        with self.assertRaises(ValueError):
            s.choose(dict(self.cfg,enabled="false"))
        with self.assertRaises(ValueError):
            s.render(self.source[0],"en",dict(self.theme,en="a\nb"))

    def test_configured_assets_and_dates(self):
        config=json.loads((s.ROOT/"scripts/seasons.json").read_text(encoding="utf-8"))
        if config["enabled"]:
            for item in config["seasons"]:
                s.day(item["start"])
                s.day(item["end"])
                self.pair(self.source,item)
        s.apply(*self.source)
