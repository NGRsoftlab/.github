"""Public GitHub discussions index and read-only moderation summary. Standard library only."""
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, quote_plus
from urllib.request import Request, urlopen
import os
import re
import unicodedata

ROOT = "/orgs/NGRsoftlab/discussions"
BASE = "https://github.com" + ROOT
INSIGHTS = "engineering-insights"
QA = "q-a"
FILTER = "is:open is:unanswered sort:date_created"
QUEUE = BASE + "/categories/q-a?discussions_q=" + quote_plus(FILTER)
DETAIL = """
query CheckQuestion($number: Int!) {
  repository(owner: "NGRsoftlab", name: ".github") {
    visibility
    discussion(number: $number) {
      number closed isAnswered category { slug } author { login }
      comments(first: 50) {
        pageInfo { hasNextPage }
        nodes {
          ...CommentFields
          replies(first: 30) { pageInfo { hasNextPage } nodes { ...CommentFields } }
        }
      }
    }
  }
}
fragment CommentFields on DiscussionComment {
  author { login __typename }
  authorAssociation createdAt isMinimized deletedAt
}
"""
NONE = "Нет комментариев"
SELF = "Только автор или бот"
PEERS = "Ответ сообщества"
TEAM = "Команда ответила"
FOLLOW = "Автор уточнил после ответа команды"
UNKNOWN = "Проверить вручную"
ORDER = [NONE, SELF, FOLLOW, UNKNOWN, PEERS, TEAM]


def stamp(text):
    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Missing timezone")
    return dt.astimezone(timezone.utc)


class Listing(HTMLParser):
    """Only parse result rows in the selected public category, never global pins."""
    def __init__(self, slug):
        super().__init__()
        self.path = ROOT + "/categories/" + slug
        self.slug = slug
        self.selected = self.results = self.empty = self.more = False
        self.filters = set()
        self.rows = []
        self.mode = None
        self.buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'input' and a.get('name') == 'discussions_q':
            self.filters = set(a.get('value', '').split())
        link = a.get('href', '').split('?')[0]
        if tag == 'a' and link == self.path and a.get('aria-current') == "page":
            self.selected = True
        if a.get('id') == 'discussions-list':
            self.results = True
        if not self.results:
            return
        if tag == 'h2' and 'blankslate-heading' in a.get('class', ''):
            self.mode, self.buf = 'h2', []
        if tag == 'a' and (a.get('rel') == 'next' or 'next_page' in a.get('class', '')):
            self.more = True
        if tag == 'a' and a.get('data-hovercard-type') == 'discussion':
            match = re.fullmatch(ROOT + '/([1-9][0-9]*)', link)
            if not match:
                raise ValueError("Unexpected discussion path")
            self.rows.append(dict(number=int(match[1]), comments=None))
            self.mode, self.buf = 'a', []
        if not self.rows:
            return
        row = self.rows[-1]
        if tag == 'relative-time' and 'date' not in row:
            row['date'] = stamp(a['datetime'])
        if tag == 'a' and link == self.path:
            row['category'] = True
        if tag == 'a' and link == ROOT + '/' + str(row['number']):
            m = re.match(r'^([0-9,]+) comments?\b', a.get('aria-label', ''))
            if m:
                row['comments'] = int(m[1].replace(',', ''))

    def handle_data(self, data):
        if self.mode:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if tag == self.mode:
            text = ' '.join(''.join(self.buf).split())
            if tag == 'h2':
                self.empty = text in ("There are no discussions here yet", "No discussions matched your search",
                                      "No discussions matched your search.", "No discussions found")
            else:
                self.rows[-1]['title'] = ''.join(ch for ch in text if unicodedata.category(ch) not in ('Cc','Cf'))
            self.mode = None

    def checked(self):
        required = {'is:open', 'sort:date_created'}
        if self.slug == QA:
            required.add('is:unanswered')
        if not self.results or not self.selected or not required <= self.filters:
            raise ValueError("GitHub category or filters not confirmed")
        if not self.rows and not self.empty:
            raise ValueError("No verifiable discussion list")
        if self.rows and self.empty:
            raise ValueError("Ambiguous result")
        if any(not (r.get('category') and r.get('title') and r.get('date')) for r in self.rows):
            raise ValueError("Incomplete result row")
        return self.rows, self.more


def download(url):
    # No token, cookies, or user-supplied URLs in public web requests.
    req = Request(url, headers={"User-Agent":"NGRsoftlab-profile-discussions/2", "Accept-Language":"en"})
    with urlopen(req, timeout=12) as res:
        loc = urlsplit(res.geturl())
        if loc.scheme != "https" or loc.netloc != "github.com" or loc.path != urlsplit(url).path:
            raise ValueError("Unexpected redirect")
        raw = res.read(6000001)
        if len(raw) > 6000000 or b'</html>' not in raw:
            raise ValueError("Incomplete GitHub HTML")
        return raw.decode("utf-8")


def listing(slug, reader=download):
    url = QUEUE if slug == QA else BASE + "/categories/engineering-insights?discussions_q=is%3Aopen+sort%3Adate_created"
    found = {}
    for page in range(1, 11):
        parser = Listing(slug)
        parser.feed(reader(url if page == 1 else url + "&page=" + str(page)))
        parser.close()
        rows, more = parser.checked()
        previous = len(found)
        found.update((row['number'], row) for row in rows)
        if page > 1 and len(found) == previous:
            raise ValueError("Pagination did not advance")
        if not more or slug == INSIGHTS:
            return list(found.values())
    raise ValueError("More than ten pages. Review Q&A manually.")


def insights(fallback):
    try:
        rows = listing(INSIGHTS)
        return sorted(((r['date'], r['number'], r['title']) for r in rows), reverse=True)[:3]
    except (OSError, ValueError, KeyError) as exc:
        print("::warning::Public listing unavailable (" + type(exc).__name__ + "). Trying API.")
        return fallback()


def classify(topic):
    if topic["closed"] or topic["isAnswered"] or topic["category"]["slug"] != QA:
        return None
    if not topic["author"]:
        return UNKNOWN
    author = topic["author"]["login"].casefold()
    main = topic["comments"]
    if main["pageInfo"]["hasNextPage"]:
        return UNKNOWN
    entries = []
    for item in main["nodes"]:
        replies = item['replies']
        if replies["pageInfo"]["hasNextPage"]:
            return UNKNOWN
        entries.extend([item, *replies["nodes"]])
    own, team, peers = [], [], []
    for comment in entries:
        if comment["isMinimized"] or comment["deletedAt"]:
            continue
        actor = comment["author"]
        if not actor:
            return UNKNOWN
        if actor["__typename"] != "User":
            continue
        when = stamp(comment["createdAt"])
        if actor["login"].casefold() == author:
            own.append(when)
        elif comment["authorAssociation"] in ("MEMBER","OWNER"):
            team.append(when)
        else:
            peers.append(when)
    if team:
        return FOLLOW if own and max(own) > max(team) else TEAM
    if peers:
        return PEERS
    return SELF if own or any(x.get("author") and x["author"]["__typename"] == "Bot" for x in entries) else UNKNOWN


def inspect_questions(rows, api):
    out = []
    check_count = 0
    for row in sorted(rows, key=lambda x:x["date"]):
        num = row["number"]
        state = NONE if row["comments"] == 0 else UNKNOWN
        if state == UNKNOWN and check_count < 20:
            check_count += 1
            try:
                topic = api(DETAIL, {"number": num})["discussion"]
                if topic and topic["number"] == num:
                    state = classify(topic)
            except (OSError, RuntimeError, ValueError, TypeError, KeyError, AttributeError) as exc:
                print("::warning::Q&A details unavailable (" + type(exc).__name__ + "). Check manually.")
                if isinstance(exc, (OSError, RuntimeError)):
                    check_count = 20
        if state is not None:
            out.append((state,row["date"],num))
    return out


def render(items, now):
    lines = ["## Q&A · NGR Softlab", "", now.strftime("%d.%m.%Y · %H:%M UTC") +
             f" · [Открыть очередь]({QUEUE})", ""]
    if not items:
        lines.append("Открытых вопросов без отмеченного решения нет.")
    else:
        def age(date):
            return max(0, int((now-date).total_seconds() // 3600))
        def waiting(row):
            return row[0] in (NONE, SELF) and age(row[1]) >= 24
        urgent = sum(waiting(row) for row in items)
        lines += [f"Без отмеченного решения — **{len(items)}**. Без ответа другого человека от 24 часов — **{urgent}**.",
                  "", "| Тема | Возраст | Статус | Действие |","| --- | ---: | --- | --- |"]
        action = {NONE:"Ответить",SELF:"Ответить",FOLLOW:"Проверить уточнение",TEAM:"Проверить решение",
                  PEERS:"Проверить ответ",UNKNOWN:"Открыть ветку"}
        ordered = sorted(items, key=lambda r:(not waiting(r), ORDER.index(r[0]),r[1]))
        for state,date,n in ordered:
            hours = age(date)
            age_label = f"{hours//24} д {hours%24} ч" if hours >= 24 else f"{hours} ч" if hours else "<1 ч"
            priority = "🔴 " if waiting((state,date,n)) else ""
            lines.append(f"| [№{n}]({BASE}/{n}) | {age_label} | {state} | {priority}{action[state]} |")
        lines += ["", "Возраст считается с открытия темы. Участники команды определяются по MEMBER и OWNER в GitHub. "
                  "Комментарий не обязательно решает вопрос. Оцените его по содержанию."]
    return "\n".join(lines)+"\n"


def report(api):
    try:
        items = inspect_questions(listing(QA), api)
        text = render(items, datetime.now(timezone.utc))
    except Exception as exc:
        print("::warning::Q&A report unavailable (" + type(exc).__name__ + "). Check category manually.")
        text = f"## Q&A · Данные недоступны\n\n[Проверить вопросы вручную]({QUEUE})\n"
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as file:
            file.write(text)
    print(text)
