"""Regression tests for bilingual project pages. No network or tokens."""
import tempfile
import unittest
from pathlib import Path

import build as b


class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed = [dict(p, stargazers_count=3, forks_count=1, pushed_at='2026-01-03T11:23:00Z')
                    for p in b.c.seed()]
        cls.data = b.package(cls.seed)
        cls.items = {p['name']:p for p in cls.data['projects']}

    def test_notes_are_bilingual(self):
        for name, row in b.project_pages.NOTES.items():
            self.assertIn(row['level'], b.project_pages.LEVELS, name)
            for lang in b.LANGUAGES:
                text = row[lang]
                self.assertTrue(text['limit'].strip())
        self.assertEqual(b.project_pages.NOTES['pulsar']['level'],'pre')

    def test_guides_link_both_ways(self):
        for lang, info in b.LANGUAGES.items():
            for group in b.seo.groups(self.data):
                guide = b.render(self.data,lang,group)
                for name in b.seo.names_for(group):
                    p = self.items[name]
                    page = b.render(self.data,lang,p)
                    self.assertIn('href="'+info['URL']+b.seo.suffix(p)+'"',guide)
                    self.assertIn('href="'+info['URL']+b.seo.suffix(group)+'"',page)
                    self.assertIn(b.seo.repository(p),page)
                    self.assertNotRegex(page,r'%%[A-Z_]+%%')

    def test_automatic_page(self):
        example = dict(self.seed[0],name='My.Project_v2',stargazers_count=4500,license={'spdx_id':'MIT'})
        data = b.package([example])
        item = data['projects'][0]
        self.assertEqual(item['route'],'projects/my.project_v2/')
        for lang,label in [('ru','Требует оценки'),('en','Needs assessment')]:
            page = b.render(data,lang,item)
            self.assertIn(label,page)
            self.assertIn('MIT',page)
            self.assertIn('href="'+b.LANGUAGES[lang]['URL']+item['route']+'"',page)
            self.assertNotIn('mc.yandex.ru',page)

    def test_untrusted_description(self):
        value = '</script><img src=x onerror=alert(0)>%%LOGO%%'
        p = dict(self.items['FileStorm'],ru=value)
        page = b.render(self.data,'ru',p)
        self.assertNotIn(value,page)
        self.assertIn('&lt;/script&gt;&lt;img',page)
        self.assertIn('%%LOGO%%',page)

    def test_only_safe_paths(self):
        for name in ('..', '.', '/root', '', 'foo/..','bad%20data','oops?','b#'):
            with self.assertRaises(ValueError):
                b.seo.project_slug(name)
            self.assertIsNone(b.indexnow.ALLOWED.fullmatch(b.BASE_URL+'projects/'+name+'/'))
        for name in ('.example','_new','-a','NGR.Test-2'):
            path = b.seo.suffix({'name':name})
            self.assertRegex(b.BASE_URL+path,b.indexnow.ALLOWED)
            self.assertNotIn('/.',path)

    def test_indexnow_ignores_counters(self):
        p = self.items['FileStorm']
        def digest(**updates):
            raw = b.render(self.data,'ru',dict(p,**updates)).encode()
            return b.indexnow.digest(b.BASE_URL+p['route'],raw)
        self.assertEqual(digest(),digest(stars=72,forks=5,updated='2026-12-30'))
        self.assertNotEqual(digest(),digest(ru='Новое описание'))
        self.assertNotEqual(digest(),digest(license='Apache-2.0'))

    def test_sitemap_and_deletion(self):
        def snapshot(rows):
            with tempfile.TemporaryDirectory() as tmp:
                b.publish(b.package(rows),Path(tmp))
                def fetch(url):
                    path = url.removeprefix(b.BASE_URL)
                    return (Path(tmp)/(path+'index.html' if url.endswith('/') else path)).read_bytes()
                return b.indexnow.snapshot(fetch)
        added = dict(self.seed[0],name='new-tool')
        before, after = snapshot(self.seed+[added]),snapshot(self.seed+[dict(added,archived=True)])
        self.assertEqual(set(before)-set(after),{v['URL']+'projects/new-tool/' for v in b.LANGUAGES.values()})

    def test_quickstart_sources_and_steps(self):
        for name, item in b.project_pages.STARTS.items():
            with self.subTest(name=name):
                self.assertRegex(item['revision'], r'^[0-9a-f]{40}$')
                self.assertRegex(item['source'], r'^[A-Za-z0-9._/-]+$')
                self.assertNotIn('..',item['source'])
                self.assertNotIn('//',item['source'])
                self.assertIn(name, b.project_pages.NOTES)
                self.assertGreaterEqual(len(item['steps']),2)
                for lang in b.LANGUAGES:
                    for part in ('title','needs','expect','gate'):
                        self.assertTrue(item[part][lang].strip())
                    for step in item['steps']+item['next']['steps']:
                        self.assertIn(step['syntax'], ('bash','go','conf','text'))
                        self.assertTrue(step['code'].strip() and step['title'][lang].strip())
                clone = item['steps'][0]['code']
                if 'git clone' in clone:
                    self.assertIn(b.seo.GITHUB+'/'+name+'.git',clone)
                    self.assertIn(item['revision'],clone)

    def test_embedded_examples(self):
        for name, item in b.project_pages.STARTS.items():
            if name not in self.items:
                continue
            for lang in b.LANGUAGES:
                with self.subTest(name=name,lang=lang):
                    page = b.render(self.data,lang,self.items[name])
                    self.assertIn('/blob/'+item['revision']+'/'+item['source'],page)
                    blocks=item['steps']+item['next']['steps']
                    self.assertEqual(page.count('class="copy-code"'),len(blocks))
                    self.assertIn(b.html.escape(item['expect'][lang]),page)
                    for i, block in enumerate(blocks,1):
                        self.assertIn(f'<code id="cmd-{i}">'+b.html.escape(block['code'])+'</code>',page)
                        self.assertIn(f'data-code="cmd-{i}"',page)
                    self.assertIn(b.html.escape(item['gate'][lang]),page)
                    self.assertIn('class="readiness"',page)

    def test_new_project_does_not_inherit_examples(self):
        project = dict(self.items['FileStorm'],name='NewRepo',guide=None)
        for lang in b.LANGUAGES:
            html = b.render({'projects':[project]},lang,project)
            self.assertNotIn('class="instruction"',html)
            self.assertNotIn('/batch-generate',html)
            self.assertIn('git clone '+b.seo.repository(project)+'.git',html)

    def test_code_is_inert(self):
        from unittest.mock import patch
        name = 'FileStorm'
        raw = '</code><script>alert(1)</script>%%LOGO%%'
        item = b.project_pages.STARTS[name]
        with patch.dict(item['steps'][1], code=raw):
            page = b.render(self.data,'ru',self.items[name])
            self.assertNotIn(raw,page)
            self.assertIn(b.html.escape(raw),page)

    def test_follow_up_is_actionable(self):
        for name, item in b.project_pages.STARTS.items():
            follow = item['next']
            self.assertTrue(follow['steps'],name)
            self.assertTrue(any(x['syntax'] != 'text' for x in follow['steps']),name)
            for lang in ('ru','en'):
                self.assertTrue(follow['title'][lang].strip(),name)
                self.assertTrue(follow['expect'][lang].strip(),name)
                if name in self.items:
                    page = b.render(self.data,lang,self.items[name])
                    block = page.split('<details class="beyond">')[1].split('</details>')[0]
                    self.assertIn(b.html.escape(follow['expect'][lang]),block)
                    self.assertIn('<code ',block)
                    self.assertEqual(block.count('class="copy-code"'),len(follow['steps']))

    def test_client_operations(self):
        for name, methods in {
            'ldapper': ('NewAuthenticatedLDAPper(', '.GetUser(', '.GetUserGroups('),
            'ngr-nats-client': ('app.New(', '.Put(', '.UpdateWithRevision('),
            'ngr-dbpool': ('GetConnectionByParams(', '.GetContext(', 'db == again'),
            'mailer': ('app.New(', '.Send(', '.Attachments'),
            'rexec': ('local.NewClient(', '.Run(', 'LsParser'),
            'ngr-sysloger': ('NewSyslogWriterWithTimeout(', '.Info(', 'LOGOUT'),
            'ssh-executor': ('ssh.Dial(', '.SendOneCommandWithErrOut(', 'id -un'),
        }.items():
            item=b.project_pages.STARTS.get(name)
            if not item:
                continue
            first='\n'.join(x['code'] for x in item['steps'])
            second='\n'.join(x['code'] for x in item['next']['steps'])
            self.assertIn(methods[0],first)
            self.assertIn(methods[1],first)
            self.assertIn(methods[2],second)

    def test_readiness_scope(self):
        for name, record in b.project_pages.NOTES.items():
            for lang in ('ru','en'):
                self.assertTrue(record[lang]['scope'].strip())
                if name not in self.items:
                    continue
                page=b.render(self.data,lang,self.items[name])
                side=page.split('<section class="readiness">')[1].split('</section>')[0]
                self.assertIn(b.html.escape(record[lang]['scope']),side)
                self.assertIn(b.html.escape(record[lang]['limit']),side)
                self.assertNotIn('Готовность к промышленной эксплуатации не подтверждена',side)
