import io
import json
import unittest
from unittest.mock import patch
from scripts import catalog as c


def project(**kw):
    return {**c.seed()[0], "name":"New", "language":"Ruby", **kw}


class CatalogTests(unittest.TestCase):
    def test_seed(self):
        rows = c.collect(c.seed())
        self.assertEqual(len(c.PROJECTS), sum(len(x) for x in rows.values()))
        for lang in (0,1):
            block = c.render(rows,lang)
            for name in c.PROJECTS:
                self.assertEqual(block.count("]("+c.URL+"/"+name+")"), 1)
            self.assertEqual(block.count("<details>"), block.count("</details>"))

    def test_exclusions(self):
        for options in [dict(private=True),dict(visibility="internal"),dict(fork=True),
                        dict(archived=True),dict(disabled=True),dict(name=".github"),
                        dict(topics=["deprecated"]),dict(name="ngr-logstash-output-clickhouse"),
                        dict(owner={"login":"other"}), dict(description="DEPRECATED."),
                        dict(mirror_url="https://example.org")]:
            with self.subTest(options=options), self.assertRaises(ValueError):
                c.collect([project(**options)])

    def test_auto_groups(self):
        for name,group in [("Astra-example","astra"),("new-ssh","access"),
                           ("something","other"),("syslog-testbed","data")]:
            self.assertTrue(c.collect([project(name=name)])[group])
        self.assertTrue(c.collect([project(topics=["qa"])])["testing"])

    def test_escape(self):
        d = "|\n</details><script>alert()</script> @test [click](bad)"
        s = c.render(c.collect([project(description=d)]),0)
        self.assertNotIn("<script>",s)
        self.assertNotIn("@test",s)
        self.assertEqual(s.count("</details>"),1)
        self.assertEqual(s.split("]("+c.URL+"/New)")[1].splitlines()[0].count("|"),3)

    def test_order_and_removal(self):
        a,b = project(name="a"), project(name="b")
        self.assertEqual(c.render(c.collect([a,b]),0), c.render(c.collect([b,a]),0))
        self.assertNotIn("[a]",c.render(c.collect([b]),0))

    def test_refresh(self):
        r=project(name="Eventra",description="Updated description",language="Go")
        for lang in (0,1):
            self.assertIn("Updated description",c.render(c.collect([r]),lang))

    def test_markers(self):
        t = "INTRO"+c.START+"old"+c.END+"FOOTER"
        updated = c.replace(t,"new")
        self.assertEqual(updated,c.replace(updated,"new"))
        self.assertTrue(updated.startswith("INTRO") and updated.endswith("FOOTER"))
        for bad in ["missing",t+t,c.END+c.START]:
            with self.assertRaises(ValueError):
                c.replace(bad,"x")

    def test_pagination(self):
        pages = [io.BytesIO(json.dumps([project(name=str(i)) for i in range(100)]).encode()),
                 io.BytesIO(json.dumps([project()]).encode())]
        with patch.object(c,"urlopen",side_effect=pages):
            self.assertEqual(len(c.fetch()),101)

    def test_fail_closed(self):
        with self.assertRaises(ValueError):
            c.collect([])
        with self.assertRaises(ValueError):
            c.collect([project(),project()])
        with patch.object(c,"urlopen",side_effect=OSError("network")):
            with self.assertRaises(OSError):
                c.fetch()
