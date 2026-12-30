import json
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts import catalog as c


def ratio(a, b):
    def luminance(code):
        channels = (int(code[i:i+2],16)/255 for i in (0,2,4))
        linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in channels]
        return .05 + sum(x*w for x,w in zip(linear,(.2126,.7152,.0722)))
    x,y = sorted([luminance(a),luminance(b)])
    return y/x


class InsightTests(unittest.TestCase):
    def test_badge_contrast(self):
        for key in c.BADGES:
            svg = c.badge_svg(key, 28)
            for color in ("927ABB","171120","6309D0","FFFFFF","C9A6FF"):
                self.assertIn("#"+color,svg)
        for bg in ("0D1117","151B23","22272E","FFFFFF"):
            self.assertGreaterEqual(ratio("927ABB",bg),3)
        for fill in ("171120","6309D0"):
            self.assertGreaterEqual(ratio("FFFFFF",fill),4.5)
        self.assertGreaterEqual(ratio("C9A6FF","171120"),3)

    def test_links_and_order(self):
        items=c.read_insights()
        for lang in (0,1):
            block=c.insights_block(items,lang)
            for i in items:
                self.assertEqual(block.count("]("+i["url"]+")"),1)
            self.assertEqual(block.count("<details>"),block.count("</details>"))
            self.assertLessEqual(block.split("<details>")[0].count("]("),3)
            for item in items:
                if item["group"]=="media":
                    self.assertNotIn(item["url"],block.split("<details>")[0])

    def test_filter(self):
        item=dict(url="https://example.org/a",en="Example",ru="Пример",
                  source_en="Author",source_ru="Автор",group="team")
        for bad in ([item,item], [dict(item,group="unknown")], [dict(item,url="javascript:test")],
                    [dict(item,ru="")], [dict(item,url="https://example.org/a)\n[bad](x")]):
            with patch.object(Path,"exists",return_value=True), patch.object(Path,"read_text",return_value=json.dumps(bad)):
                with self.assertRaises(ValueError):
                    c.read_insights()

    def test_no_articles(self):
        self.assertEqual(c.insights_block([],0),"")
        self.assertEqual(c.insights_block([],1),"")
        with patch.object(Path,"exists",return_value=False):
            self.assertEqual(c.read_insights(),[])

    def test_two_languages(self):
        entries=[dict(url="https://example.org/a",en="Example",ru="Пример",
                      source_en="Author",source_ru="Автор",group="team")]
        self.assertIn("Пример", c.insights_block(entries,1))
        self.assertIn("Example", c.insights_block(entries,0))
        self.assertNotIn("<details>",c.insights_block(entries,0))
