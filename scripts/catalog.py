"""Refresh both catalogs and embed the Russian edition in the profile. Requires Python 3.10+ and no packages."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import os
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ORG = "NGRsoftlab"
URL = f"https://github.com/{ORG}"
ASSETS = f"https://raw.githubusercontent.com/{ORG}/.github/main/profile/assets"
START, END = "<!-- catalog:start -->", "<!-- catalog:end -->"
PROJECTS = json.loads((ROOT / "scripts/projects.json").read_text(encoding="utf-8"))
GROUPS = {
    "testing": ("Security testing & QA", "Тестирование систем защиты и QA"),
    "access": ("Directory services & remote access", "Службы каталогов и удалённый доступ"),
    "backend": ("Backend libraries", "Библиотеки для бэкенда"),
    "data": ("Events & data pipelines", "События и обработка данных"),
    "devops": ("Build & deployment tools", "Сборка и развёртывание"),
    "astra": ("Astra Linux containers", "Контейнеры на Astra Linux"),
    "other": ("Other public projects", "Другие публичные проекты"),
}
RULES = {
    "astra": r"astra(?:linux)?",
    "testing": r"testing|loadtest(?:ing)?|qa|test|allure|benchmark|тестирование",
    "access": r"ldap|oidc|oauth2|ssh|rbac|sso|iam|active-directory",
    "data": r"nats|jetstream|clickhouse|logstash|syslog|kafka|etl|data-engineering",
    "devops": r"docker|devops|ci-cd|container|kubernetes|helm|ansible|image|nexus",
    "backend": r"backend|library|sdk|golang|go-library|middleware",
}
SKIP = {".github", ".github-private", "ngr-logstash-output-clickhouse",
        "ngr-emailer", "ngr-ldapper", "error-lib", "ngr-crypter",
        "ngr-websocket", "cpython", "icap", "joern", "jruby",
        "afc-crs-all-you-need-is-a-fuzzing-brain"}


RELEASE_LIMIT = 5


def request_page(url):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "NGR-profile-catalog"}
    token = os.environ.get("CATALOG_GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers=headers), timeout=20) as response:
                batch = json.load(response)
            if not isinstance(batch, list):
                raise ValueError("Unexpected GitHub response")
            return batch
        except HTTPError as exc:
            if exc.code not in (500, 502, 503, 504) or attempt == 2:
                raise
        except (URLError, TimeoutError, ConnectionError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def pages(path):
    sep = "&" if "?" in path else "?"
    for page in range(1, 101):
        batch = request_page(f"https://api.github.com/{path}{sep}per_page=100&page={page}")
        yield from batch
        if len(batch) < 100:
            return
    raise ValueError("Unexpected pagination depth")


def fetch():
    return list(pages(f"orgs/{ORG}/repos?type=public&sort=full_name&direction=asc"))


def latest_releases(rows):
    """Choose one full release per eligible repository by actual publication time."""
    choices = []
    for name in sorted(entry[1] for group in rows.values() for entry in group):
        newest = None
        for item in pages(f"repos/{ORG}/{name}/releases"):
            if item["draft"] or item["prerelease"] or not item["published_at"]:
                continue
            tag = item["tag_name"]
            if not isinstance(tag, str) or not tag:
                raise ValueError("Bad release tag in " + name)
            dt = datetime.fromisoformat(item["published_at"].replace("Z", "+00:00"))
            if dt.tzinfo is None:
                raise ValueError("Missing UTC offset in " + name)
            when = dt.astimezone(timezone.utc)
            if newest is None or (when, tag) > (newest[0], newest[2]):
                newest = (when, name, tag)
        if newest:
            choices.append(newest)
    # Stable ties use project name. Commit dates and GitHub's Latest badge are irrelevant.
    return sorted(choices, key=lambda x: x[0], reverse=True)[:RELEASE_LIMIT]


def release_block(entries, lang):
    if not entries:
        return ""
    title = ("Latest releases", "Последние релизы")[lang]
    header = ("| Project | Release | Published (UTC) |",
              "| Проект | Версия | Дата публикации (UTC) |")[lang]
    lines = ["", "", "## " + title, "", header, "|---|---|---|"]
    for when, name, tag in entries:
        project = f"{URL}/{name}"
        link = f"{project}/releases/tag/{quote(tag, safe='')}"
        label = re.sub(r"[^a-zA-Z0-9.+-]", lambda m: f"&#{ord(m[0])};", tag)
        day = when.strftime(("%Y-%m-%d", "%d.%m.%Y")[lang])
        lines.append(f"| [{name}]({project}) | [{label}]({link}) | {day} |")
    return "\n".join(lines)


def signature(text):
    return hashlib.sha256(" ".join(text.split()).casefold().encode()).hexdigest()[:16]


def plain(text):
    # Prevent repository metadata from introducing Markdown, mentions or HTML.
    text = " ".join(text.split())[:220]
    return re.sub(r"[^\w\s.,:+/–—()-]", lambda m: f"&#{ord(m[0])};", text)


def categorize(repo):
    topics = repo.get("topics") or []
    tags = " ".join([repo["name"], *topics]).lower()
    for key, pattern in RULES.items():
        if re.search(r"(?<![a-z0-9])(?:" + pattern + r")(?![a-z0-9])", tags):
            return key
    return "backend" if repo.get("language") == "Go" else "other"


def collect(repos):
    rows = {g: [] for g in GROUPS}
    known = {n.lower(): (i, p) for i, (n, p) in enumerate(PROJECTS.items())}
    seen = set()
    for r in repos:
        if (r["private"] or r.get("visibility") != "public" or r["fork"]
                or r["archived"] or r["disabled"] or r.get("mirror_url")
                or r["owner"]["login"].lower() != ORG.lower()):
            continue
        name = r["name"]
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", name):
            raise ValueError("Invalid project name")
        key = name.lower()
        about = (r.get("description") or "").strip()
        tags = r.get("topics") or []
        if (key in SKIP or set(tags) & {"deprecated", "mirror", "legacy", "archived"}
                or re.search(r"(?i)\b(deprecated|fork(?:ed)?|mirror|копия|устарел[ао]?)\b", about)):
            continue
        if key in seen:
            raise ValueError("Duplicate project during pagination. Retry later.")
        seen.add(key)
        index, item = known.get(key, (999, {}))
        group = item.get("group") or categorize(r)
        desc = plain(about)
        if item and (not about or signature(about) == item["about_hash"]):
            texts = (item["en"], item["ru"])
        else:
            texts = (desc or "See project README", desc or "См. README проекта")
        rows[group].append((index, name, plain(r.get("language") or "—"), texts))
    if not seen:
        raise ValueError("Empty catalog. Retaining both existing files.")
    return rows


# The entries are curated, but visibility follows the live catalog.
# Each fragment points to a specific example in the project's README.
GUIDES = (
    (("Eventra", "что-можно-проверить", "Explore SIEM test scenarios", "Выбрать сценарий проверки SIEM"),
     ("FileStorm", "первая-задача", "Generate six files in a minute", "Создать шесть файлов за минуту"),
     ("Allure-Hub", "быстрый-старт", "Host Allure reports with Docker", "Развернуть Allure Hub в Docker")),
    (("ldapper", "quick-start", "Connect to Active Directory", "Подключиться к Active Directory"),
     ("mailer", "bulk-send", "Send personalized email in bulk", "Отправить персонализированные письма"),
     ("rexec", "quick-start", "Upload and verify a file via SSH", "Передать и проверить файл по SSH")),
)


def task_links(rows, lang):
    """Build direct links without empty columns or references to excluded projects."""
    available = {name.casefold(): name for entries in rows.values() for _, name, _, _ in entries}
    headers = (("Testing tools", "Go examples"), ("Тестирование", "Примеры на Go"))[lang]
    columns = []
    for title, guides in zip(headers, GUIDES):
        links = []
        for project, fragment, en, ru in guides:
            name = available.get(project.casefold())
            if name:
                links.append(f"[{(en, ru)[lang]}]({URL}/{name}#{fragment}) · {name}")
        if links:
            columns.append((title, links))
    if not columns:
        return []
    if len(columns) == 1:
        title, links = columns[0]
        return [f"**{title}**", ""] + [f"- {link}" for link in links] + [""]
    table = ["| " + " | ".join(title for title, _ in columns) + " |", "|---|---|"]
    for i in range(max(len(links) for _, links in columns)):
        table.append("| " + " | ".join(links[i] if i < len(links) else "" for _, links in columns) + " |")
    return table + [""]


def render(rows, lang):
    labels = [("Project", "Purpose", "Language"), ("Проект", "Назначение", "Язык")][lang]
    count = sum(map(len, rows.values()))
    if lang:
        noun = "проектов" if count % 100 in (11, 12, 13, 14) else {1:"проект", 2:"проекта", 3:"проекта", 4:"проекта"}.get(count % 10, "проектов")
        lines = [f"**{count} {noun}** · Раскройте раздел, чтобы выбрать инструмент."]
    else:
        lines = [f"**{count} {'project' if count == 1 else 'projects'}** · Expand a section to explore the tools."]
    lines = task_links(rows, lang) + lines
    for key, entries in rows.items():
        if not entries:
            continue
        title = GROUPS[key][lang]
        lines += ["", "<details>", f'<summary><img src="{ASSETS}/icons/{key}.svg" width="20" height="20" alt=""> &nbsp;<strong>{title}</strong> · {len(entries)}</summary>', "",
                  "| " + " | ".join(labels) + " |", "|---|---|---|"]
        for _, name, language, texts in sorted(entries, key=lambda x:(x[0],x[1].casefold())):
            lines.append(f"| [{name}]({URL}/{name}) | {texts[lang]} | {language} |")
        lines += ["", "</details>"]
    return "\n".join(lines)


def replace(text, block):
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise ValueError("Missing or duplicate catalog markers")
    return text.split(START)[0] + START + "\n\n" + block + "\n\n" + END + text.split(END)[1]


def seed():
    return [dict(name=n, language=p["language"], description="", owner={"login":ORG},
                 private=False, visibility="public", fork=False, archived=False, disabled=False)
            for n,p in PROJECTS.items()]


# Keep the Russian document editable on its own. Its body is copied into the
# public profile, so readers never have to open a repository file to switch.
RU_BEGIN = "<!-- inline-ru:start (generated from profile/README.ru.md) -->"
RU_END = "<!-- inline-ru:end -->"
EN_BEGIN = "<!-- inline-en:start -->"
EN_END = "<!-- inline-en:end -->"
OLD_SWITCH = re.compile(
    r'<strong>English</strong>\s*·\s*<a\s+href="[^"]*README\.ru\.md">Русский</a>\s*(?:\|\s*)?',
    re.I,
)


def russian_body(text):
    # Skip only the original Russian banner and navigation. Keep custom copy.
    body = re.sub(r'\A\s*<p [^>]*><img [^>]*banner\.png[^>]*></p>\s*', '', text, count=1)
    body = re.sub(r'\A\s*<p [^>]*>[^\n]*<strong>Русский</strong>[^\n]*</p>\s*',
                  '', body, count=1)
    if START not in body or END not in body:
        raise ValueError("Missing Russian catalog")
    return body.replace(START, '').replace(END, '').strip()


def embed_language(english, russian):
    # Independent <details> sections work even when GitHub strips attributes.
    section = (RU_BEGIN + '\n<details>\n<summary><strong>Русский</strong></summary>\n\n'
               + russian_body(russian) + '\n\n</details>\n' + RU_END)
    markers = (RU_BEGIN, RU_END, EN_BEGIN, EN_END)
    if any(m in english for m in markers):
        if (any(english.count(m) != 1 for m in markers)
                or [english.index(m) for m in markers] != sorted(english.index(m) for m in markers)):
            raise ValueError("Check the inline language markers in profile/README.md")
        before, _, rest = english.partition(RU_BEGIN)
        after = rest.partition(RU_END)[2]
        return before + section + after

    nav = OLD_SWITCH.search(english)
    if not nav or len(OLD_SWITCH.findall(english)) != 1:
        raise ValueError("Expected the original English/Russian link. No files written.")
    end = english.find("</p>", nav.end())
    if end == -1 or end >= english.index(START):
        raise ValueError("Unexpected navigation. No files written.")
    end += len("</p>")
    header = OLD_SWITCH.sub("", english[:end], count=1).rstrip()
    body = english[end:].strip()
    return (header + "\n\n" + section + "\n\n" + EN_BEGIN
            + "\n<details open>\n<summary><strong>English</strong></summary>\n\n"
            + body + "\n\n</details>\n" + EN_END + "\n")


def update_profiles(rows, releases=()):
    paths = [ROOT / "profile" / name for name in ("README.md", "README.ru.md")]
    old = [p.read_text(encoding="utf-8") for p in paths]
    en, ru = [replace(text, render(rows, lang) + release_block(releases, lang)) for lang, text in enumerate(old)]
    updated = [embed_language(en, ru), ru]
    if updated[0].count(START) != 1 or updated[0].count(END) != 1:
        raise ValueError("Ambiguous catalog markers")
    changes = {p: new for p, prev, new in zip(paths, old, updated) if prev != new}
    for path, content in changes.items():
        path.write_text(content, encoding="utf-8")
    print(f"{sum(map(len,rows.values()))} projects, {len(changes)} files changed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true", help="Render the bundled snapshot without network access")
    args = parser.parse_args()
    rows = collect(seed() if args.sample else fetch())
    # Complete all network reads first. A failed page must never publish a partial list.
    releases = [] if args.sample else latest_releases(rows)
    print(f"{len(releases)} published releases selected")
    update_profiles(rows, releases)


if __name__ == "__main__":
    main()
