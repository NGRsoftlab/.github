import json
import re
import unittest
import build as b


class PortalTests(unittest.TestCase):
    def setUp(self):
        self.items = [dict(project, stargazers_count=4, forks_count=1,
                           pushed_at='2026-01-03T11:23:00Z') for project in b.c.seed()]

    def test_excludes_nonpublic_and_forks(self):
        changes = [dict(private=True), dict(visibility='private'), dict(fork=True),
                   dict(archived=True), dict(disabled=True), dict(owner={'login':'else'}),
                   dict(mirror_url='https://example.com')]
        extra = [dict(self.items[0],name=f'removed-{n}',**v) for n,v in enumerate(changes)]
        self.assertEqual(b.metadata(self.items+extra),b.metadata(self.items))

    def test_new_project(self):
        new = dict(self.items[0], name='ExampleRepo', description='A new project', stargazers_count=900)
        p = b.metadata(self.items + [new])[0]
        self.assertEqual(p['name'],'ExampleRepo')
        self.assertEqual(p['updated'],'2026-01-03')
        self.assertIsNone(p['guide'])

    def test_empty_source_aborts(self):
        with self.assertRaises(ValueError):
            b.metadata([])

    def test_invalid_stats_abort(self):
        with self.assertRaises(ValueError):
            b.metadata([dict(self.items[0],forks_count=-1)])

    def test_release_links(self):
        sample = '| [Example](https://github.com/NGRsoftlab/Example) | [v1](https://github.com/NGRsoftlab/Example/releases/tag/v1) | 2026-01-15 |'
        self.assertEqual(b.releases(sample)[0]['tag'],'v1')
        with self.assertRaises(ValueError):
            b.releases(sample.replace('github.com','example.org'))

    def test_discussions(self):
        sample = '<!-- discussions:start -->\n- [TITLE](https://github.com/orgs/NGRsoftlab/discussions/22) · 2026\n<!-- discussions:end -->'
        row = b.discussions(sample.replace('TITLE','Hello'),sample.replace('TITLE','Привет'))[0]
        self.assertEqual((row['number'],row['en'],row['ru']),('22','Hello','Привет'))

    def test_html_embedding(self):
        data = dict(example='</script><script>alert(1)</script>&')
        page = b.render(data)
        self.assertEqual(page.count('</script>'),2)
        self.assertNotIn(data['example'],page)
        self.assertEqual(json.loads(re.search('const db=(.*);',page)[1]),data)

    def test_profile_integration(self):
        data = b.package(self.items)
        page = b.render(data)
        self.assertNotRegex(page,r'%%[A-Z]+%%')
        self.assertTrue(all(p['ru'] and p['en'] for p in data['projects']))
        self.assertTrue(all(a['url'].startswith('https://') for a in data['articles']))
        ids = re.findall(r'\bid="([^"]+)"',page.split('<script>')[0])
        self.assertEqual(len(ids),len(set(ids)))
