"""Offline checks for share previews as seen by clients without JavaScript."""
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import build


class Head(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.meta = {}
        self.feed(path.read_text(encoding="utf-8").split("</head>")[0])

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'html':
            self.lang = values['lang']
        if tag != 'meta':
            return
        key = values.get('property') or values.get('name')
        if key:
            if key in self.meta:
                raise ValueError(f'Duplicate metadata field {key}')
            self.meta[key] = values['content']


class ShareTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        build.publish({}, self.root)
        self.ru = Head(self.root/'index.html')
        self.en = Head(self.root/'en'/'index.html')

    def test_language(self):
        self.assertEqual(self.ru.lang, 'ru')
        self.assertEqual(self.en.lang, 'en')
        self.assertEqual(self.ru.meta['og:url'], build.BASE_URL)
        self.assertEqual(self.en.meta['og:url'], build.BASE_URL+'en/')
        self.assertNotEqual(self.ru.meta['og:description'], self.en.meta['og:description'])
        self.assertNotEqual(self.ru.meta['og:image'], self.en.meta['og:image'])

    def test_share_meta(self):
        for head in (self.ru, self.en):
            m = head.meta
            self.assertEqual(m['og:type'], 'website')
            self.assertEqual(m['twitter:card'], 'summary_large_image')
            self.assertEqual(m['og:locale'].split('_')[0], head.lang)
            for name in ('title','description','image','image:alt'):
                self.assertEqual(m['og:'+name], m['twitter:'+name])
                self.assertTrue(m['og:'+name].strip())
            self.assertNotIn('%%', str(m))

    def test_local_png(self):
        for head in (self.ru, self.en):
            m = head.meta
            self.assertEqual(m['og:image:type'], 'image/png')
            self.assertEqual((m['og:image:width'],m['og:image:height']),('1200','630'))
            self.assertTrue(m['og:image'].startswith(build.BASE_URL))
            filename = m['og:image'].removeprefix(build.BASE_URL)
            self.assertRegex(filename, r'^share-' + head.lang + r'-[a-f0-9]{12}[.]png$')
            data = (self.root/filename).read_bytes()
            self.assertEqual(data, (build.HERE/f'share-{head.lang}.png').read_bytes())
            self.assertLess(len(data), 1024*1024)
