import io
import os
import struct
import unittest
import zlib
from email.message import Message
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import check as c

GH = "https://github.com/NGRsoftlab/Eventra"
RAW = "https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/"
ARTICLE = '<article class="markdown-body"><h2><a id="user-content-быстрый-старт"></a></h2></article>'


def response(data, mime="text/html", url=GH):
    obj = io.BytesIO(data)
    obj.headers = Message()
    obj.headers["Content-Type"] = mime
    obj.geturl = lambda: url
    return obj


def error(code):
    return HTTPError(GH, code, "test", {}, None)


def chunk(tag, data):
    return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))


class LinkTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root/"profile").mkdir()
        for name in c.FILES:
            (self.root/name).write_text(
                f'[Eventra]({GH})\n[x]({GH}#быстрый-старт)\n<img src="{RAW}banner.png">\n'
                f'<a href="{GH}?foo=1&amp;bar=2">Test</a>\n', encoding="utf-8")

    def test_extract_both(self):
        found = c.extract(self.root)
        self.assertEqual(len(found),4)
        self.assertIn(GH+"?foo=1&bar=2",found)
        self.assertEqual(found[GH+"#быстрый-старт"],[(p,2) for p in c.FILES])

    def test_empty_profile(self):
        (self.root/c.FILES[0]).write_text("nothing here")
        with self.assertRaises(ValueError):
            c.extract(self.root)

    def test_deduplicate_and_match(self):
        page=c.inspect_body(GH,ARTICLE.encode(),"text/html",GH)
        getter=Mock(return_value=page)
        found=[GH,GH+"#быстрый-старт",GH+"#"+c.quote("быстрый-старт"),GH+"#быстрый-старт-2"]
        results,count=c.audit(found,getter)
        self.assertEqual(count,1)
        getter.assert_called_once_with(GH)
        self.assertEqual([results[u].state for u in found],["ok","ok","ok","error"])
        self.assertIn("#быстрый-старт", results[found[-1]].reason)

    def test_incomplete_html(self):
        result=c.inspect_body(GH,b"<html>loading</html>","text/html",GH)
        self.assertEqual(c.evaluate(GH+"#old",result).state,"warn")
        self.assertEqual(c.inspect_body(GH,b"<title>Just a moment</title>","text/html",GH).state,"warn")
        self.assertEqual(c.inspect_body(GH,b"x","text/html","https://github.com/login").state,"warn")

    def test_draft_no_network(self):
        url="https://github.com/NGRsoftlab/.github/issues/new?title=A"
        getter=Mock()
        results,count=c.audit([url,url+"&body=demo"],getter)
        self.assertEqual(count,0)
        getter.assert_not_called()
        self.assertEqual(results[url].state,"error")
        self.assertEqual(results[url+"&body=demo"].state,"draft")

    def test_scope_and_redirect(self):
        for url in ["file:///tmp/sample","http://github.com/","https://github.com@outside.invalid/",
                    "https://github.com.outside.invalid/", "https://127.0.0.1/", "https://github.com:444/"]:
            self.assertFalse(c.allowed(url))
            with self.assertRaises(HTTPError):
                c.SafeRedirect().redirect_request(c.Request(GH),None,302,"",{},url)

    def test_http_and_retry(self):
        for code in (404,410):
            opener=Mock()
            opener.open.side_effect=[error(code),error(code)]
            self.assertEqual(c.fetch(GH,opener,lambda _:None).state,"error")
            self.assertEqual(opener.open.call_count,2)
        for code in (401,403,429,500,502,503,504):
            opener=Mock()
            opener.open.side_effect=[error(code),error(code)]
            self.assertEqual(c.fetch(GH,opener,lambda _:None).state,"warn")

    def test_recovery(self):
        for failure in (TimeoutError(),error(404),error(503)):
            opener=Mock()
            opener.open.side_effect=[failure,response(ARTICLE.encode())]
            self.assertEqual(c.fetch(GH,opener,lambda _:None).state,"ok")
        opener=Mock()
        opener.open.side_effect=[TimeoutError(),error(404)]
        self.assertEqual(c.fetch(GH,opener,lambda _:None).state,"warn")

    def test_png(self):
        header=struct.pack(">IIBBBBB",1,1,8,2,0,0,0)
        png=(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+chunk(b'IDAT',zlib.compress(bytes(4)))+chunk(b'IEND',b''))
        self.assertTrue(c.png_valid(png))
        for bad in [b"PNG as text",png[:-1],png[:-1]+bytes(1),png[:19]+b'abc'+png[22:]]:
            self.assertEqual(c.inspect_body(RAW+"banner.png",bad,"image/png",RAW).state,"error")

    def test_svg(self):
        for data,expected in [(b'<svg xmlns="http://www.w3.org/2000/svg"/>',"ok"),(b"<html/>","error"),(b"<svg>","error")]:
            self.assertEqual(c.inspect_body(RAW+"stats.svg?v=42",data,"image/svg+xml",RAW).state,expected)

    def test_summary_and_status(self):
        summary=self.root/"summary.md"
        with patch.dict(os.environ,{"GITHUB_STEP_SUMMARY":str(summary),"GITHUB_ACTIONS":"true"}),patch("sys.stdout",new_callable=io.StringIO) as log:
            for state,exit_code in (("warn",0),("error",1)):
                with patch.object(c,"audit",side_effect=lambda found: ({k:c.Result(state,"message") for k in found},4)):
                    self.assertEqual(c.main(self.root),exit_code)
            self.assertIn("::warning file=profile/README.md,line=2",log.getvalue())
            self.assertIn("::error file=profile/README.md,line=2",log.getvalue())
            self.assertIn("profile/README.ru.md:2",summary.read_text())
            self.assertNotIn("?foo=1",summary.read_text())
