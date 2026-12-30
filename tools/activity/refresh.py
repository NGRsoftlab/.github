"""Generate the bilingual profile's 12-month activity chart using public data only."""
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts import catalog as c

UTC = timezone.utc
START, END = "<!-- activity:start -->", "<!-- activity:end -->"
MONTHS = ["Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
          "янв фев мар апр май июн июл авг сен окт ноя дек".split()]


def period(now):
    current = now.year * 12 + now.month - 1
    return [f"{i // 12:04}-{i % 12 + 1:02}" for i in range(current - 11, current + 1)]


def commits(name, since):
    try:
        yield from c.pages(f"repos/{c.ORG}/{name}/commits?since={since}")
    except HTTPError as exc:
        if exc.code != 409 or json.loads(exc.read()).get("message") != "Git Repository is empty.":
            raise


def snapshot(repos, now, read=commits):
    now = now.astimezone(UTC)
    months = period(now)
    start = datetime.fromisoformat(months[0] + "-01T00:00:00+00:00")
    since = (start - timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    names = sorted(row[1] for group in c.collect(repos).values() for row in group)
    if not names:
        raise ValueError("Empty catalog. Keeping previous profile.")
    counts = {month: {} for month in months}
    for name in names:
        seen = set()
        for row in read(name, since):
            if len(row["parents"]) > 1 or row["sha"] in seen:
                continue
            seen.add(row["sha"])
            stamp = row["commit"]["committer"]["date"]
            dt = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                raise ValueError("Missing timezone")
            if start <= dt <= now:
                bucket = counts[dt.astimezone(UTC).strftime("%Y-%m")]
                bucket[name] = bucket.get(name, 0) + 1
    return counts, len(names)


def month(key, ru, year=False):
    name = MONTHS[ru][int(key[-2:]) - 1]
    return name + (" " + key[:4] if year else "")


def chart(data, ru, dark):
    bg, border, ink, muted, bar, accent = (
        ("#171421", "#493C63", "#FAF8FF", "#D7CCED", "#BC9AFE", "#E0CFFF")
        if dark else ("#FAF8FF", "#E1D9F3", "#211439", "#493660", "#7134CB", "#5303B6"))
    title = "Активные проекты по месяцам" if ru else "Active projects by month"
    current = "Текущий месяц" if ru else "Current month"
    result = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="768" height="238" viewBox="0 0 768 238" role="img">',
        f'<title>{title}</title>',
        '<defs><pattern id="stripe" patternUnits="userSpaceOnUse" width="7" height="7">',
        f'<path d="M-1 1L1 -1M0 7L7 0M6 8L8 6" stroke="{accent}" stroke-width="3"/></pattern></defs>',
        f'<rect x="1" y="1" width="766" height="236" rx="16" stroke="{border}" stroke-width="1.5" fill="{bg}"/>',
        '<g font-family="Arial, Liberation Sans, sans-serif">',
        f'<text x="24" y="36" font-size="23" font-weight="bold" fill="{ink}">{title}</text>',
        f'<text x="744" y="35" text-anchor="end" font-size="18" fill="{muted}">{current}</text>',
        f'<rect x="{583 if ru else 605}" y="20" width="16" height="16" rx="3" stroke="{accent}" fill="url(#stripe)"/>',
        f'<path d="M24 91H744M24 141H744" stroke="{border}" stroke-dasharray="3 5"/>',
        f'<path d="M24 191H744" stroke="{border}" stroke-width="2"/>',
        '<g text-anchor="middle" font-size="21">']
    maximum = max(1, max(map(len, data.values())))
    for i, (key, projects) in enumerate(data.items()):
        x = 54 + i * 60
        n = len(projects)
        h = round(100 * n / maximum, 2)
        top = 191 - h
        r = min(5, h / 2)
        if n:
            fill = f'fill="{bar}"' if i < 11 else f'fill="url(#stripe)" stroke="{accent}" stroke-width="1.5"'
            result.append(f'<path d="M{x-18} 191V{top+r}q0 -{r} {r} -{r}h{36-2*r}q{r} 0 {r} {r}V191Z" {fill}/>')
        color = muted if i < 11 else accent
        result.append(f'<text x="{x}" y="{top-10}" font-weight="bold" fill="{ink}">{n}</text>')
        result.append(f'<text x="{x}" y="218" fill="{color}">{month(key, ru)}</text>')
    return "\n".join(result + ["</g></g></svg>", ""])


def block(data, total, ru, urls):
    first, last = next(iter(data)), next(reversed(data))
    span = f"{month(first, ru, True)} – {month(last, ru, True)}"
    active = len(set().union(*data.values()))
    count = sum(sum(bucket.values()) for bucket in data.values())
    if ru:
        title = "Активность разработки"
        unit = ("коммитов" if 11 <= count % 100 <= 14 else
                {1: "коммит", 2: "коммита", 3: "коммита", 4: "коммита"}.get(count % 10, "коммитов"))
        stats = f"**{count}** {unit} · Активные проекты — **{active} из {total}**"
        alt = "Число активных проектов по месяцам. Данные приведены в таблице ниже."
        summary = "Данные по месяцам и методика подсчёта"
        info = ("Проект активен в месяце, если в его основной ветке есть хотя бы один коммит "
                "за этот месяц. Учитываем текущий состав публичного каталога и дату коммита по UTC. "
                "Коммиты слияния исключаем. Текущий месяц ещё идёт.")
        header = "| Месяц | Активные проекты | Коммиты |"
    else:
        title = "Development activity"
        unit = "commit" if count == 1 else "commits"
        stats = f"**{count}** {unit} · **{active} of {total}** projects updated"
        alt = "Active projects by month. See the table below for exact counts."
        summary = "Monthly data and counting method"
        info = ("A project is active in a month if its default branch contains at least one commit "
                "dated that month. We use the current public catalog and UTC committer dates. "
                "Merge commits are excluded. The current month is still in progress.")
        header = "| Month | Active projects | Commits |"
    rows = [f"| {month(key, ru, True)} | {len(values)} | {sum(values.values())} |"
            for key, values in data.items()]
    return "\n".join([START, f"## {title}", "", f"{span} · {stats}", "",
                      "<picture>", f'  <source media="(prefers-color-scheme: dark)" srcset="{urls[1]}">',
                      f'  <img width="100%" src="{urls[0]}" alt="{alt}">', "</picture>", "",
                      "<details>", f"<summary>{summary}</summary>", "", info, "", header,
                      "| --- | ---: | ---: |", *rows, "", "</details>", END])


def insert(text, section):
    if text.count(c.END) != 1:
        raise ValueError("Check catalog markers")
    prefix, _, tail = text.partition(c.END)
    if START not in tail and END not in tail:
        return prefix + c.END + "\n\n" + section + tail
    if tail.count(START) != 1 or tail.count(END) != 1 or tail.index(START) >= tail.index(END):
        raise ValueError("Check activity markers")
    return prefix + c.END + tail.partition(START)[0] + section + tail.partition(END)[2]


def update(data, total, profile):
    files = {}
    en, ru = profile / "README.md", profile / "README.ru.md"
    for lang, path in enumerate((en, ru)):
        urls = []
        for theme in ("light", "dark"):
            svg = chart(data, lang, theme == "dark")
            name = f"activity-{('en', 'ru')[lang]}-{theme}.svg"
            files[profile / "assets" / "activity" / name] = svg
            version = hashlib.sha256(svg.encode()).hexdigest()[:12]
            urls.append(f"{c.ASSETS}/activity/{name}?v={version}")
        files[path] = insert(path.read_text(encoding="utf-8"), block(data, total, lang, urls))
    files[en] = c.embed_language(files[en], files[ru])
    changed = {p: text for p, text in files.items() if not p.exists() or p.read_text(encoding="utf-8") != text}
    for path, text in changed.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return len(changed)


if __name__ == "__main__":
    data, total = snapshot(c.fetch(), datetime.now(UTC))
    print(f"{total} projects, {update(data, total, ROOT / 'profile')} files changed")
