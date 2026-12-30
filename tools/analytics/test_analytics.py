from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import os,json,unittest
import report as r

def example(n=2, count=3):
    return f'''<a href="/orgs/NGRsoftlab/discussions" aria-current="page">All</a>
        <input name="discussions_q" value="sort:date_created ">
        <a href="/orgs/NGRsoftlab/discussions/1">Pin</a>
        <h2 id="discussions-list">Discussions</h2>
        <button aria-label="Upvote: {count}"></button>
        <a data-hovercard-type="discussion" href="/orgs/NGRsoftlab/discussions/{n}">Sample title</a>
        <relative-time datetime="2026-12-30T00:00:00Z">Dec 30</relative-time>
        <a aria-label="Q&amp;A (category)" href="/orgs/NGRsoftlab/discussions/categories/q-a">Q&amp;A</a>
        <a aria-label="1 comment: hidden-login" href="/orgs/NGRsoftlab/discussions/{n}">1</a>'''

class Monitoring(unittest.TestCase):
    def setUp(self):
        self.items=json.loads((r.HERE/'start.json').read_text(encoding='utf-8'))

    def test_seed(self):
        self.assertEqual(len(self.items),2)
        self.assertEqual([sum(v['stars'] for v in x['repos'].values()) for x in self.items],[63,80])

    def test_no_titles_authors_or_pins(self):
        topics=r.discussions(lambda _:example())
        self.assertEqual(topics,{'2':dict(comments=1,group='q-a',votes=3,date='2026-12-30')})

    def test_paginated(self):
        responses=[example()+'<a rel="next">Next</a>',example(1,0)]
        result=r.discussions(lambda _:responses.pop(0))
        self.assertEqual(len(result),2)
        self.assertEqual(result['1']['votes'],0)

    def test_refuse_partial(self):
        for html in ('login',example().replace('sort:date_created',''),example()+'<a rel="next">Next</a>'):
            with self.assertRaises(ValueError):
                r.discussions(lambda _:html)

    def test_history(self):
        pt=dict(self.items[-1],at="2027-01-01T04:00:00+00:00")
        self.assertEqual(r.merge(self.items,self.items,pt),self.items+[pt])

    def test_bounds(self):
        from datetime import timedelta
        many=[dict(self.items[0],at=(r.datetime(2025,1,1,tzinfo=r.timezone.utc)+timedelta(days=n)).isoformat()) for n in range(125)]
        self.assertEqual(len(r.merge([],many,self.items[-1])),120)

    def test_unknowns(self):
        item=dict(self.items[-1])
        item.pop('topics')
        self.assertIn('| Темы | — | — |',r.summary([item]))
        self.assertIn('| Комментарии | 0 | — |',r.summary(self.items))

    def test_scope(self):
        a,b,c=r.catalog.seed()[:3]
        rows=[dict(obj,stargazers_count=3,forks_count=1) for obj in [a,dict(b,fork=True),dict(c,archived=True)]]
        self.assertEqual(list(r.projects(rows)),[a['name']])

    def test_file_round_trip(self):
        with TemporaryDirectory() as d,patch.dict(os.environ,{'GITHUB_STEP_SUMMARY':''}),patch('builtins.print'):
            out=Path(d)
            self.items[-1]['repos']['mailer']['language']='</script><bad>'
            r.export(self.items,out)
            self.assertEqual(json.loads((out/'history.json').read_text()),self.items)
            html=(out/'NGR_Analytics.html').read_text()
            self.assertNotIn('</script><bad>',html)
            self.assertNotIn('/*HISTORY*/[]',html)

    def test_stats_in_profile(self):
        count,activity=r.profile_counts()
        self.assertGreaterEqual(count,0)
        self.assertEqual(len(activity),12)
