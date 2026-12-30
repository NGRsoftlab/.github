"""Read-only discussions monitor tests with synthetic public pages and API metadata."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tools.discussions import monitor as m

NOW = datetime(2026,12,30,17,tzinfo=timezone.utc)


def page(slug, empty=False, number=12):
    path = m.ROOT + '/categories/' + slug
    filter_text = m.FILTER if slug == m.QA else 'is:open sort:date_created'
    header = (f'<input name="discussions_q" value="{filter_text}">'
              f'<a aria-current="page" href="{path}">Selected</a>'
              f'<a href="{m.ROOT}/1">Pinned announcement</a><h2 id="discussions-list">Posts</h2>')
    if empty:
        return header + '<h2 class="blankslate-heading">There are no discussions here yet</h2>'
    link = f"{m.ROOT}/{number}"
    return (header + f'<a data-hovercard-type="discussion" href="{link}">Example &amp; test</a>'
            f'<relative-time datetime="2026-12-29T17:00:00Z">Date</relative-time>'
            f'<a href="{path}?x=y">Category</a><a href="{link}" aria-label="0 comments: dummy">0</a>')


def group(nodes):
    return {"nodes": list(nodes), "pageInfo":{"hasNextPage": False}}


def note(login="other",role="NONE",hour=1,**kwargs):
    return dict({"author":{"login": login,"__typename":"User"}, "authorAssociation":role,
                 "createdAt": f"2026-12-30T{hour:02d}:00:00Z", "isMinimized":False,
                 "deletedAt":None,"replies":group([])},**kwargs)


def question(*comments):
    return dict(closed=False,isAnswered=False,number=12,category={"slug":"q-a"},
                author={"login":"asker"}, comments=group(comments))


class MonitorTests(unittest.TestCase):
    def test_public_page_skips_pins(self):
        rows=m.listing(m.INSIGHTS,lambda url:page(m.INSIGHTS))
        self.assertEqual([(r["number"],r["title"],r["comments"]) for r in rows],[(12,"Example & test",0)])

    def test_empty(self):
        self.assertEqual(m.listing(m.QA,lambda _:page(m.QA,True)),[])
        self.assertIn("решения нет",m.render([],NOW))

    def test_incomplete(self):
        for text in ("Login", page(m.QA).replace("is:unanswered",""),
                     page(m.QA).replace("relative-time","div"),page(m.INSIGHTS)):
            with self.assertRaises(ValueError):
                m.listing(m.QA,lambda _:text)

    def test_pagination(self):
        html=[page(m.QA)+'<a rel="next">Next</a>',page(m.QA,number=14)]
        rows=m.listing(m.QA,lambda _:html.pop(0))
        self.assertEqual([x['number'] for x in rows],[12,14])

    def test_fallback(self):
        with patch.object(m,"listing",side_effect=ValueError):
            self.assertEqual(m.insights(lambda: ["backup"]),["backup"])

    def test_obsolete_results(self):
        for field in ("closed","isAnswered"):
            topic=question()
            topic[field]=True
            self.assertIsNone(m.classify(topic))

    def test_author_and_bot(self):
        self.assertEqual(m.classify(question(note("Asker","MEMBER"))),m.SELF)
        self.assertEqual(m.classify(question(note(author={"__typename":"Bot","login":"bot"}))),m.SELF)

    def test_hidden_and_deleted(self):
        self.assertEqual(m.classify(question(note(role="OWNER",isMinimized=True),
                                             note(role="MEMBER",deletedAt="now"))),m.UNKNOWN)

    def test_team_and_nested_replies(self):
        self.assertEqual(m.classify(question(note(role="COLLABORATOR"))),m.PEERS)
        self.assertEqual(m.classify(question(note(replies=group([note("a","MEMBER",2)])))),m.TEAM)
        self.assertEqual(m.classify(question(note("a","OWNER"),note("asker",hour=2))),m.FOLLOW)

    def test_incomplete_comments(self):
        t=question(note("member","OWNER"))
        t["comments"]["pageInfo"]["hasNextPage"]=True
        self.assertEqual(m.classify(t),m.UNKNOWN)

    def test_unavailable_details(self):
        row=m.listing(m.QA,lambda _:page(m.QA))[0]
        row["comments"]=3
        self.assertEqual(m.inspect_questions([row],Mock(side_effect=RuntimeError))[0][0],m.UNKNOWN)

    def test_public_report_no_personal_data(self):
        rows=m.listing(m.QA,lambda _:page(m.QA))
        api=Mock(side_effect=AssertionError)
        text=m.render(m.inspect_questions(rows,api),NOW)
        self.assertIn("🔴",text)
        self.assertIn("№12",text)
        self.assertNotIn("Example",text)
        self.assertNotIn("dummy",text)
        self.assertNotIn("🔴",m.render([(m.NONE,NOW-timedelta(hours=23),1)],NOW))

    def test_error_is_not_an_empty_queue(self):
        with patch.object(m,"listing",side_effect=ValueError), patch("builtins.print") as log, \
             patch.dict(m.os.environ, {"GITHUB_STEP_SUMMARY":""}):
            m.report(Mock())
            self.assertIn("Данные недоступны",log.call_args.args[0])
