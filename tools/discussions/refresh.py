"""Publish up to three public Engineering Insights topics in the NGR profile."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import json
import os
import sys
import time
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts import catalog

BASE = "https://github.com/orgs/NGRsoftlab/discussions"
SLUG = "engineering-insights"
BEGIN = "<!-- discussions:start -->"
END = "<!-- discussions:end -->"
LIMIT = 3
CATEGORY = """
query ProfileCategory($slug: String!) {
  repository(owner: "NGRsoftlab", name: ".github") {
    visibility
    discussionCategory(slug: $slug) { id slug }
  }
}
"""
POSTS = """
query ProfilePosts($category: ID!, $count: Int!) {
  repository(owner: "NGRsoftlab", name: ".github") {
    visibility
    discussions(first: $count, categoryId: $category, states: [OPEN],
                orderBy: {field: CREATED_AT, direction: DESC}) {
      nodes { number title createdAt closed category { id slug } }
    }
  }
}
"""

# Optional editorial translation. A changed title always overrides an old translation.
EN_TITLES = {
    (2, "FileStorm: генератор создал шесть файлов. Почему папка пуста?"):
        "FileStorm created six files. Why is the folder empty?",
}


def github(query, variables):
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("Missing GH_TOKEN for GitHub GraphQL")
    request = Request("https://api.github.com/graphql",
                      data=json.dumps(dict(query=query, variables=variables)).encode(),
                      headers={"Authorization": "Bearer " + token,
                               "Content-Type": "application/json",
                               "User-Agent": "NGR-profile-discussions"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=20) as response:
                payload = json.load(response)
            break
        except HTTPError as exc:
            if exc.code not in (500, 502, 503, 504) or attempt == 2:
                raise
        except (URLError, TimeoutError, ConnectionError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)
    if payload.get("errors"):
        raise RuntimeError("GitHub GraphQL error. Verify discussions: read and source repository.")
    repo = payload["data"]["repository"]
    if not repo or repo["visibility"] != "PUBLIC":
        raise RuntimeError("Public profile source unavailable")
    return repo


def latest(request=github):
    category = request(CATEGORY, {"slug": SLUG})["discussionCategory"]
    if not category or not category["id"] or category["slug"] != SLUG:
        raise ValueError("Check Engineering Insights category slug")
    rows = request(POSTS, {"category": category["id"], "count": LIMIT})["discussions"]["nodes"]
    if not isinstance(rows, list):
        raise ValueError("Missing discussions list")
    result = {}
    for post in rows:
        if post["category"] != category or post["closed"] is not False:
            continue
        num = post["number"]
        if type(num) is not int or num <= 0 or not isinstance(post["title"], str):
            raise ValueError("Invalid discussion")
        title = " ".join(post["title"].split())
        title = "".join(ch for ch in title if unicodedata.category(ch) not in ("Cc", "Cf"))
        created = datetime.fromisoformat(post["createdAt"].replace("Z", "+00:00"))
        if not title.strip() or created.tzinfo is None:
            raise ValueError("Invalid discussion date or title")
        result[num] = (created.astimezone(timezone.utc), num, title)
    return sorted(result.values(), reverse=True)[:LIMIT]


def block(entries, ru):
    if not entries:
        return ""
    heading = "Обсуждения на GitHub" if ru else "GitHub Discussions"
    lines = [BEGIN, "## " + heading, ""]
    for stamp, num, title in entries:
        label = title if ru else EN_TITLES.get((num, title), title)
        if len(label) > 125:
            label = label[:124].rstrip() + "…"
        # Only the escaped title is rendered. The URL comes from a validated integer.
        date = stamp.strftime("%d.%m.%Y") if ru else stamp.strftime("%d %b %Y").lstrip("0")
        lines.append(f"- [{catalog.plain(label)}]({BASE}/{num}) · {date}")
    all_topics, ask = (("Все обсуждения", "Вопросы и ответы") if ru
                       else ("All discussions", "Q&A"))
    lines += ["", f"[{all_topics}]({BASE}) · [{ask}]({BASE}/categories/q-a)", END]
    return "\n".join(lines)


def insert(text, section):
    # The inline RU copy precedes the single catalog end marker in the EN file.
    if text.count(catalog.END) != 1:
        raise ValueError("Check catalog markers")
    before, _, tail = text.partition(catalog.END)
    if BEGIN in tail or END in tail:
        if (tail.count(BEGIN) != 1 or tail.count(END) != 1 or tail.index(BEGIN) >= tail.index(END)
                or "<!--" in tail.partition(BEGIN)[2].partition(END)[0]):
            raise ValueError("Check discussions markers")
        left, right = tail.partition(BEGIN)[0], tail.partition(END)[2]
        if not section and left.endswith("\n\n"):
            left = left[:-2]
        tail = left + section + right
    elif section:
        tail = "\n\n" + section + tail
    return before + catalog.END + tail


def update(profile, entries):
    paths = [profile / name for name in ("README.md", "README.ru.md")]
    old = [p.read_text(encoding="utf-8") for p in paths]
    en, ru = [insert(text, block(entries, lang)) for lang, text in enumerate(old)]
    updated = (catalog.embed_language(en, ru), ru)
    for count, text in zip((2, 1), updated):
        if any(text.count(marker) != (count if entries else 0) for marker in (BEGIN, END)):
            raise ValueError("Unexpected discussions outside the profile footer")
    changes = [(p, new) for p, prev, new in zip(paths, old, updated) if prev != new]
    for path, text in changes:
        path.write_text(text, encoding="utf-8")
    return len(changes)


if __name__ == "__main__":
    from tools.discussions import monitor
    monitor.report(github)
    entries = monitor.insights(latest)
    changed = update(ROOT / "profile", entries)
    print(f"{len(entries)} open Engineering Insights topics, {changed} files changed")
