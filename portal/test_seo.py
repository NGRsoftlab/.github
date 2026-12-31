"""Verify what a crawler can discover without executing JavaScript."""
import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET
import build as b


class Source(HTMLParser):
    def __init__(self, path):
        super().__init__()
        text = path.read_text(encoding='utf-8')
        self.links, self.langs, self.canonicals = [], {}, []
        self.headings = 0
        self.feed(text)
        self.schema = json.loads(re.search(r'id="schema">(.+?)</script>', text)[1])

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'a':
            self.links.append(values.get('href'))
        if tag == 'h1':
            self.headings += 1
        if tag == 'link' and values.get('rel') == 'alternate':
            self.langs[values['hreflang']] = values['href']
        if tag == 'link' and values.get('rel') == 'canonical':
            self.canonicals.append(values['href'])


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.data = b.package([dict(p, stargazers_count=0, forks_count=0) for p in b.c.seed()])
        b.publish(cls.data, cls.root)
        cls.urls = [e.text for e in ET.parse(cls.root/'sitemap.xml').iterfind('.//{*}loc')]
        cls.docs = {url: Source(cls.root/url.removeprefix(b.BASE_URL)/'index.html') for url in cls.urls}

    def test_sitemap(self):
        actual = {b.BASE_URL + str(f.relative_to(self.root)).removesuffix('index.html')
                  for f in self.root.rglob('index.html') if f.parent.name != 'ldap-ssh'}
        self.assertCountEqual(self.urls, actual)
        self.assertTrue(all('?' not in u and '#' not in u for u in self.urls))
        groups = b.seo.groups(self.data)
        self.assertEqual(len(self.urls), 2*(1+len(groups)+len(self.data['projects'])))

    def test_canonical_and_languages(self):
        for url, page in self.docs.items():
            self.assertEqual(page.canonicals, [url])
            self.assertEqual(page.headings, 1)
            self.assertEqual(page.langs[page.schema['inLanguage']], url)
            self.assertEqual(set(page.langs), {'ru','en','x-default'})
            for href in page.langs.values():
                self.assertEqual(self.docs[href].langs, page.langs)

    def test_links_without_scripts(self):
        for lang in b.LANGUAGES:
            url = b.LANGUAGES[lang]['URL']
            links = self.docs[url].links
            for p in self.data['projects']:
                self.assertIn(b.seo.repository(p), links)
                self.assertIn(url+b.seo.suffix(p),links)
            for item in self.data['articles'] + self.data['releases']:
                self.assertIn(item['url'], links)
            for group in b.seo.groups(self.data):
                self.assertIn(url+b.seo.suffix(group),links)

    def test_jsonld_matches_visible_links(self):
        for url, page in self.docs.items():
            self.assertEqual(page.schema['url'], url)
            if '/projects/' in url:
                self.assertEqual(page.schema['@type'],'SoftwareSourceCode')
                self.assertIn(page.schema['codeRepository'],page.links)
                continue
            if '/topics/' in url:
                self.assertEqual(page.schema['@type'],'TechArticle')
                for item in page.schema['about']:
                    self.assertIn(item['codeRepository'],page.links)
                continue
            rows = page.schema['mainEntity']['itemListElement']
            self.assertEqual(len(rows), page.schema['mainEntity']['numberOfItems'])
            for pos, entry in enumerate(rows,1):
                self.assertEqual(entry['position'],pos)
                self.assertIn(entry['url'], page.links)

    def test_automatic_selection(self):
        new = dict(self.data['projects'][0], group='other', name='brand-new')
        data = {'projects':[new]}
        self.assertEqual(b.seo.groups(data), [])
        self.assertEqual(len(list(b.seo.pages(data,b.LANGUAGES))), 4)
        self.assertIn('/brand-new', b.render(data,'ru'))

    def test_removed_repository_disables_only_affected_guide(self):
        rows = [p for p in self.data['projects'] if p['name'] != 'FileStorm']
        before = set(b.seo.groups(self.data))
        self.assertEqual(set(b.seo.groups({'projects':rows})),before-{'files'})

    def test_guides_are_articles_not_duplicate_catalogs(self):
        for url in self.docs:
            page = (self.root/url.removeprefix(b.BASE_URL)/'index.html').read_text(encoding='utf-8')
            self.assertNotIn('class="directory"',page)
            if '/topics/' in url:
                self.assertNotIn('class="card static"',page)
                self.assertEqual(page.count('<li>'),3)
                self.assertIn('<table>',page)
                self.assertIn('<aside>',page)
            elif '/projects/' not in url:
                self.assertIn('id="manuals"',page)

    def test_guides_have_matching_translations(self):
        slugs=set()
        for topic in b.seo.TOPICS.values():
            self.assertNotIn(topic['slug'],slugs)
            slugs.add(topic['slug'])
            for lang in ('ru','en'):
                self.assertEqual(len(topic[lang]['rows']),len(topic['tools']))
                self.assertEqual(len(topic[lang]['steps']),3)
                self.assertTrue(topic[lang]['example'] and topic[lang]['limit'])

    def test_untrusted_project_description(self):
        payload = '</script><img src=x onerror=alert(0)>%%DATA%%'
        project = dict(self.data['projects'][0],ru=payload)
        text = b.render({'projects':[project]})
        self.assertNotIn(payload,text)
        self.assertIn('&lt;/script&gt;&lt;img',text)
        schema = json.loads(re.search(r'id="schema">(.+?)</script>',text)[1])
        self.assertEqual(schema['mainEntity']['itemListElement'][0]['description'],payload)

    def test_scoped_guides(self):
        for key, names in [('testing', {'Eventra','pulsar'}), ('files', {'FileStorm'}),
                           ('reports',{'Allure-Hub'}), ('backend',{'ngr-dbpool','ngr-cacher'}),
                           ('mail',{'mailer'}), ('syslog',{'ngr-sysloger'})]:
            self.assertEqual(b.seo.names_for(key), names)

    def test_exercises_and_quick_start_anchors(self):
        for lang, group, url in b.seo.pages(self.data, b.LANGUAGES):
            if not isinstance(group, str):
                continue
            topic = b.seo.TOPICS[group]
            check = topic[lang]['check']
            self.assertIsInstance(topic['correct_first'],bool)
            self.assertNotEqual(check['correct'],check['alternative'])
            self.assertTrue(topic['sample'] and all(check.values()))
            text = (self.root/url.removeprefix(b.BASE_URL)/'index.html').read_text(encoding='utf-8')
            self.assertEqual(text.count('<details name="answer">'),2)
            self.assertIn(b.html.escape(check['reason']), text)
            links = {a.split('#')[0] for a in self.docs[url].links if a.endswith('#quickstart')}
            self.assertEqual(len(links),len(b.seo.names_for(group)))
            for link in links:
                project = (self.root/link.removeprefix(b.BASE_URL)/'index.html').read_text(encoding='utf-8')
                self.assertEqual(project.count('id="quickstart"'),1)

    def test_preview_metadata(self):
        for group in ('files', self.data['projects'][0]):
            url = b.BASE_URL+'share-ru-sample.png'
            html = b.render(self.data,'ru',group,url)
            self.assertIn(f'property="og:image" content="{url}"', html)
            self.assertIn(f'name="twitter:image" content="{url}"', html)
            self.assertEqual(json.loads(re.search(r'id="schema">(.+?)</script>',html)[1])['image'],url)
            self.assertTrue(b.cover_job('ru',group)['title'])

    def test_browser_is_optional(self):
        from unittest.mock import patch
        with patch.object(b.shutil,'which',return_value=None):
            self.assertEqual(b.covers(self.data,self.root),{})
