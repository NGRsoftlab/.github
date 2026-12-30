"""Offline checks for the profile Discussions section, including both languages."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.discussions import refresh as d

CAT = {"id": "test", "slug": d.SLUG}


def node(n=2, **changes):
    return dict({"number": n, "title": f"Post {n}", "createdAt": f"2026-12-{n:02d}T12:00:00Z",
                 "category": CAT, "closed": False}, **changes)


def sample(*nodes):
    api = Mock(side_effect=[{"discussionCategory": CAT}, {"discussions": {"nodes": list(nodes)}}])
    result = d.latest(api)
    api.assert_called_with(d.POSTS, {"category": "test", "count": 3})
    return result


class DiscussionTests(unittest.TestCase):
    def test_limit_order_and_duplicates(self):
        rows = sample(node(3), node(4), node(4), node(2), node(5))
        self.assertEqual([x[1] for x in rows], [5, 4, 3])

    def test_category_and_open_only(self):
        self.assertEqual(sample(node(1, category={"id":"other","slug":"announcements"}),
                                node(2, closed=True)), [])

    def test_bad_inputs(self):
        for item in (node(title=" "), node(createdAt="2026-01-01"), node(number="2/other")):
            with self.assertRaises(ValueError):
                sample(item)

    def test_missing_category(self):
        with self.assertRaises(ValueError):
            d.latest(lambda *_: {"discussionCategory": None})

    def test_partial_or_private(self):
        for response in ({"errors": [{"message": "sample"}], "data": {}},
                         {"data": {"repository": {"visibility": "PRIVATE"}}}):
            with patch.dict(d.os.environ, {"GH_TOKEN": "dummy"}), \
                 patch.object(d, "urlopen", return_value=io.BytesIO(json.dumps(response).encode())), \
                 self.assertRaises(RuntimeError):
                d.github(d.CATEGORY, {"slug":d.SLUG})

    def test_escaped_title(self):
        out = d.block(sample(node(title="Hi\n](https://bad.invalid) @a <!-- catalog:end -->")), 1)
        for token in ("[Hi\n", "](https://bad", "@a", d.catalog.END):
            self.assertNotIn(token, out)

    def test_translation_reverts_on_edit(self):
        (num, title), translated = next(iter(d.EN_TITLES.items()))
        self.assertIn(translated[:-1], d.block(sample(node(num, title=title)), 0))
        self.assertIn("Corrected", d.block(sample(node(num, title="Corrected")), 0))

    def test_invalid_markers(self):
        for text in ("", d.catalog.END + d.END, d.catalog.END + d.BEGIN * 2 + d.END,
                     d.catalog.END + d.BEGIN + "<!-- activity:start -->" + d.END):
            with self.assertRaises(ValueError):
                d.insert(text, "x")

    def test_empty_and_idempotent(self):
        src = d.catalog.END + "\n\n<!-- activity:start -->\nRest"
        out = d.insert(src, d.block(sample(node()), 1))
        self.assertEqual(out, d.insert(out, d.block(sample(node()), 1)))
        self.assertEqual(src, d.insert(out, d.block([], 1)))

    def test_bilingual_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp)
            for name in ("README.md", "README.ru.md"):
                (profile/name).write_bytes((d.ROOT/"profile"/name).read_bytes())
            d.update(profile, sample(node()))
            self.assertEqual(d.update(profile, sample(node())), 0)
            en = (profile/"README.md").read_text(encoding="utf-8")
            self.assertEqual(en.count(d.BASE + "/2)"), 2)
            self.assertEqual(d.catalog.replace(en, "new catalog").count(d.BEGIN), 2)
            self.assertEqual(d.update(profile, []), 2)
            self.assertNotIn(d.BEGIN, (profile/"README.md").read_text(encoding="utf-8"))
