import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError
from scripts import catalog as c


def rel(tag, day=1, **fields):
    return dict(dict(tag_name=tag, published_at=f"2026-03-{day:02d}T12:00:00Z",
                     draft=False, prerelease=False), **fields)


def rows(*names):
    return c.collect([dict(c.seed()[0], name=n) for n in names])


class ReleaseTests(unittest.TestCase):
    def test_select_latest_by_publication(self):
        items = [rel("rc", 30, prerelease=True), rel("unreleased", 31, draft=True),
                 rel("v1", 1), rel("v3", 3), rel("v2", 2), rel("none", published_at=None)]
        with patch.object(c, "pages", return_value=items):
            found = c.latest_releases(rows("Eventra"))
        self.assertEqual([x[2] for x in found], ["v3"])

    def test_five_distinct_projects_and_stable_order(self):
        def fake(path):
            idx = int(path.split("/")[2][1:])
            return [rel("v1", 1), rel("v2", idx)]
        with patch.object(c, "pages", side_effect=fake):
            found = c.latest_releases(rows(*["p"+str(i) for i in range(1,8)]))
        self.assertEqual([x[1] for x in found], ["p7","p6","p5","p4","p3"])

    def test_empty(self):
        with patch.object(c, "pages", return_value=[]):
            found = c.latest_releases(rows("mailer"))
        self.assertEqual(found, [])
        self.assertEqual(c.release_block(found, 0), "")
        self.assertEqual(c.release_block(found, 1), "")

    def test_second_page_and_token(self):
        data = [io.BytesIO(json.dumps([rel("rc", prerelease=True)]*100).encode()),
                io.BytesIO(json.dumps([rel("ok")]).encode())]
        with patch.dict(c.os.environ, CATALOG_GITHUB_TOKEN="dummy"), patch.object(c, "urlopen", side_effect=data) as call:
            found = c.latest_releases(rows("mailer"))
        self.assertEqual(found[0][2], "ok")
        request = call.call_args.args[0]
        self.assertTrue(request.full_url.endswith("/mailer/releases?per_page=100&page=2"))
        self.assertEqual(request.get_header("Authorization"), "Bearer dummy")

    def test_special_tag_and_timezone(self):
        with patch.object(c, "pages", return_value=[rel("lib/v2|[x]", published_at="2026-04-02T01:00:00+03:00")]):
            found = c.latest_releases(rows("mailer"))
        en, ru = [c.release_block(found, i) for i in (0,1)]
        self.assertIn("lib%2Fv2%7C%5Bx%5D", en)
        self.assertNotIn("|[x]", en)
        self.assertIn("2026-04-01", en)
        self.assertIn("01.04.2026", ru)

    def test_filters_before_lookup(self):
        data=[dict(c.seed()[0], name="ok"),dict(c.seed()[0],name="forked",fork=True),
              dict(c.seed()[0],name="old",archived=True), dict(c.seed()[0],name="hidden",private=True)]
        with patch.object(c, "pages", return_value=[]) as get:
            c.latest_releases(c.collect(data))
        get.assert_called_once_with("repos/NGRsoftlab/ok/releases")

    def test_failure_does_not_publish_partial_data(self):
        failure=HTTPError("https://api.github.com",403,"rate limit",{},None)
        with patch.object(c, "fetch", return_value=c.seed()), patch.object(c,"request_page",side_effect=[[rel("v1")],failure]), patch.object(c,"update_profiles") as save, patch("sys.argv",["catalog.py"]):
            with self.assertRaises(HTTPError):
                c.main()
            save.assert_not_called()

    def test_retry_transient_failure(self):
        with patch.object(c, "urlopen", side_effect=[TimeoutError(),io.BytesIO(b"[]")]), patch.object(c.time, "sleep"):
            self.assertEqual(c.latest_releases(rows("mailer")), [])

    def test_repeated_generation_and_removal(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            (root/"profile").mkdir()
            for lang in ("README.md","README.ru.md"):
                (root/"profile"/lang).write_bytes((c.ROOT/"profile"/lang).read_bytes())
            with patch.object(c,"ROOT",root), patch.object(c,"pages",return_value=[rel("v1")]):
                sample=rows("rexec")
                found=c.latest_releases(sample)
                c.update_profiles(sample,found)
                en=root/"profile/README.md"
                ru=root/"profile/README.ru.md"
                first=en.read_bytes(),ru.read_bytes()
                self.assertEqual(en.read_text().count("/releases/tag/v1"),2)
                self.assertEqual(ru.read_text().count("/releases/tag/v1"),1)
                c.update_profiles(sample,found)
                self.assertEqual(first,(en.read_bytes(),ru.read_bytes()))
                c.update_profiles(sample,[])
                self.assertNotIn("/releases/tag/",en.read_text())
                self.assertNotIn("Последние релизы", ru.read_text())
