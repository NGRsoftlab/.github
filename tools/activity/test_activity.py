"""Offline regression tests. No network or edits to the checkout."""
from datetime import datetime
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import xml.etree.ElementTree as ET

import refresh as a

NOW = datetime(2026, 12, 30, tzinfo=a.UTC)
REPO = a.c.seed()[0]


def row(date="2026-03-01T10:00:00Z", sha="ab", parents=1):
    return {"sha": sha, "parents": [{}] * parents, "commit": {"committer": {"date": date}}}


class Activity(unittest.TestCase):
    def test_january_rollover(self):
        months = a.period(datetime(2027, 1, 1, tzinfo=a.UTC))
        self.assertEqual((months[0], months[-1], len(months)), ("2026-02", "2027-01", 12))

    def test_boundary_and_utc(self):
        def read(name, since):
            self.assertEqual(since, "2025-12-31T23:59:59Z")
            return [row("2026-01-01T00:00:00Z", "a", 0), row("2025-12-31T23:59:59Z", "b"),
                    row("2026-03-01T01:00:00+02:00", "c"), row("2026-12-31T00:00:00Z", "d")]
        data, _ = a.snapshot([REPO], NOW, read)
        self.assertEqual([len(x) for x in data.values()], [1, 1] + [0]*10)

    def test_catalog_filters(self):
        bad = [dict(REPO, **kv) for kv in (dict(fork=True), dict(archived=True), dict(private=True),
                                            dict(name=".github"), dict(disabled=True))]
        data, total = a.snapshot([REPO] + bad, NOW, lambda *_: [])
        self.assertEqual(total, 1)
        self.assertFalse(any(data.values()))

    def test_deduplicate_per_repo_and_exclude_merges(self):
        data, _ = a.snapshot([REPO, dict(REPO, name="example-project")], NOW,
                             lambda *_: [row(), row(), row(sha="cd", parents=2)])
        self.assertEqual(list(data["2026-03"].values()), [1, 1])

    def test_error_is_not_zero(self):
        with patch.object(a.c, "pages", side_effect=TimeoutError), self.assertRaises(TimeoutError):
            a.snapshot([REPO], NOW)

    def test_empty_git_repo_only(self):
        for msg in ("Git Repository is empty.", "Other conflict"):
            exc = HTTPError("", 409, "", {}, io.BytesIO(a.json.dumps({"message":msg}).encode()))
            with patch.object(a.c, "pages", side_effect=exc):
                if msg.startswith("Git"):
                    self.assertEqual(list(a.commits("repo", "date")), [])
                else:
                    with self.assertRaises(HTTPError):
                        list(a.commits("repo", "date"))

    def test_blank_chart_and_each_theme(self):
        data, _ = a.snapshot([REPO], NOW, lambda *_: [])
        svgs = [a.chart(data, lang, theme) for lang in (0, 1) for theme in (True, False)]
        self.assertEqual(len(set(svgs)), 4)
        for svg in svgs:
            self.assertEqual(ET.fromstring(svg).tag.split("}")[-1], "svg")
            self.assertEqual(svg.count(">0</text>"), 12)

    def test_daily_run(self):
        data, n = a.snapshot([REPO], NOW, lambda *_: [row()])
        with tempfile.TemporaryDirectory() as tmp:
            profile = Path(tmp)
            for name in ("README.md", "README.ru.md"):
                (profile/name).write_bytes((a.ROOT/"profile"/name).read_bytes())
            a.update(data, n, profile)
            self.assertEqual(a.update(data, n, profile), 0)
            en = (profile/"README.md").read_text(encoding="utf-8")
            self.assertEqual(en.count(a.START), 2)
            self.assertEqual(en.count(a.END), 2)
            self.assertIn("**1** коммит ·", en)
            self.assertIn("**1** commit ·", en)
            for img in (profile/"assets/activity").glob("*.svg"):
                self.assertIn(img.name+"?v="+a.hashlib.sha256(img.read_bytes()).hexdigest()[:12], en)
            self.assertEqual(len(list((profile/"assets/activity").glob("*.svg"))), 4)
            self.assertEqual(a.c.replace(en, "next catalog").count(a.START), 2)

    def test_marker_damage(self):
        for damaged in ("", a.c.END+a.END, a.c.END+a.START*2+a.END, a.c.END+a.END+a.START):
            with self.assertRaises(ValueError):
                a.insert(damaged, "test")

    def test_preserve_adjacent_sections(self):
        text = "intro" + a.c.END + "\n\n## Get involved\n\ncustom text"
        changed = a.insert(text, a.START + "chart" + a.END)
        self.assertTrue(changed.endswith("## Get involved\n\ncustom text"))
        self.assertEqual(a.insert(changed, "new chart"), "intro"+a.c.END+"\n\nnew chart\n\n## Get involved\n\ncustom text")
