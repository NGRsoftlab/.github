import io
import json
import re
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET
from scripts import catalog as c


def project(name, stars, lang="Go", **options):
    return {**c.seed()[0], "name":name, "language":lang, "stargazers_count":stars, **options}


def release(tag, **options):
    return dict(tag_name=tag, published_at="2026-03-19T13:00:00Z",
                **{"draft":False,"prerelease":False,**options})


class BadgeTests(unittest.TestCase):
    def test_only_eligible(self):
        repos = [project("A",2),project("B",3,"go"),project("C",1,None),
                 project("D",9,"PHP",archived=True),project("E",9,"C",fork=True),
                 project(".github",100,"Ruby"),project("Old",44,"Rust",topics=["deprecated"])]
        self.assertEqual(c.statistics(repos,c.collect(repos),0),
                         dict(projects=3,languages=1,stars=6,releases=0))

    def test_release_total_not_limited_to_five(self):
        rows=c.collect([project("R"+str(i),0) for i in range(7)])
        batch=[release("v1"),release("v2"),release("v2"),release("rc",prerelease=True),
               release("draft",draft=True)]
        with patch.object(c,"pages",return_value=batch) as calls:
            visible,total = c.release_summary(rows)
            self.assertEqual(calls.call_count,7)
            self.assertEqual(len(visible),5)
            self.assertEqual(total,14)

    def test_bad_values(self):
        for v in [None,-1,True,"24","<script>"]:
            repos=[project("a",v)]
            with self.assertRaises(ValueError):
                c.statistics(repos,c.collect(repos),0)
            with self.assertRaises(ValueError):
                c.badge_svg("stars",v)

    def test_svg(self):
        for name in c.BADGES:
            for n in (0,10,1234567):
                svg=c.badge_svg(name,n)
                node=ET.fromstring(svg)
                self.assertIn(str(n),node.attrib["aria-label"])
                self.assertNotIn("href",svg)
                self.assertNotIn("script",svg)
                self.assertIn("#6309D0",svg)

    def test_change_one_badge(self):
        source='<p><img src="banner.png"></p>\n\nHello'
        stats=dict(projects=28,languages=5,stars=12,releases=9)
        first,assets=c.add_badges(source,stats)
        self.assertEqual((first,assets),c.add_badges(first,stats))
        self.assertLess(first.index("banner.png"),first.index(c.BADGE_START))
        second,new=c.add_badges(first,dict(stats,stars=13))
        self.assertEqual([p.name for p in assets if assets[p]!=new[p]],["stars.svg"])
        self.assertEqual(second.count(c.BADGE_START),1)
        self.assertTrue(second.endswith("Hello"))
        self.assertEqual(len(set(first.splitlines())-set(second.splitlines())),1)
        with self.assertRaises(ValueError):
            c.add_badges(second+c.BADGE_END,stats)

    def test_two_runs(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            (root/"profile").mkdir()
            for f in ("README.md","README.ru.md"):
                (root/"profile"/f).write_bytes((c.ROOT/"profile"/f).read_bytes())
            def mock(request,timeout):
                data = [project("rexec",1),project("mailer",2)] if "/orgs/" in request.full_url else [release("1.0")]
                return io.BytesIO(json.dumps(data).encode())
            with patch.object(c,"ROOT",root),patch.object(c,"urlopen",side_effect=mock) as get,patch.object(sys,"argv",["catalog.py"]):
                c.main()
                self.assertEqual(get.call_count,3)
                original={p:p.read_bytes() for p in root.rglob("*") if p.is_file()}
                self.assertEqual(len(original),6)
                text=(root/"profile/README.md").read_text()
                self.assertEqual(text.count("/stats/"),4)
                self.assertIn('alt="Stars 3"',text)
                self.assertIn('alt="Releases 2"',text)
                self.assertIn("Последние релизы",text)
                self.assertIn("Latest releases",text)
                with patch.object(Path,"write_text",side_effect=AssertionError("Unexpected write")):
                    c.main()
                self.assertEqual(get.call_count,6)
