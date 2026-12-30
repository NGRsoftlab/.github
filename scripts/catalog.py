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

if __package__:
    from . import seasonal
else:
    import seasonal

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


def release_summary(rows):
    """Choose one full release per eligible repository by actual publication time."""
    choices = []
    count = 0
    for name in sorted(entry[1] for group in rows.values() for entry in group):
        newest = None
        tags = set()
        for item in pages(f"repos/{ORG}/{name}/releases"):
            if item["draft"] or item["prerelease"] or not item["published_at"]:
                continue
            tag = item["tag_name"]
            if not isinstance(tag, str) or not tag:
                raise ValueError("Bad release tag in " + name)
            if tag in tags:
                continue
            tags.add(tag)
            count += 1
            dt = datetime.fromisoformat(item["published_at"].replace("Z", "+00:00"))
            if dt.tzinfo is None:
                raise ValueError("Missing UTC offset in " + name)
            when = dt.astimezone(timezone.utc)
            if newest is None or (when, tag) > (newest[0], newest[2]):
                newest = (when, name, tag)
        if newest:
            choices.append(newest)
    # Stable ties use project name. Commit dates and GitHub's Latest badge are irrelevant.
    return sorted(choices, key=lambda x: x[0], reverse=True)[:RELEASE_LIMIT], count


def latest_releases(rows):
    return release_summary(rows)[0]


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


# The catalog doubles as a task picker. New repositories need no manual entry.
TASKS = {
    "testing": ("Test a security system or compare test runs", "Проверить систему защиты или сравнить прогоны тестов"),
    "access": ("Connect to LDAP or work over SSH", "Подключиться к LDAP или работать по SSH"),
    "backend": ("Add email, caching or logging to a service", "Добавить в сервис почту, кеш или логирование"),
    "data": ("Send or enrich events with Syslog, NATS or Logstash", "Передавать и обогащать события в Syslog, NATS и Logstash"),
    "devops": ("Build an image or publish artifacts to Nexus", "Собрать образ или загрузить артефакты в Nexus"),
    "astra": ("Choose an Astra Linux container", "Выбрать контейнер на Astra Linux"),
}
ASTRA_SECTIONS = {
    "base": ("Base images for applications", "Базовые образы для приложений"),
    "build": ("Build environments", "Среды сборки"),
    "services": ("Servers, databases and Docker", "Серверы, базы данных и Docker"),
    "other": ("Other images", "Другие образы"),
}


def guide_link(name, item, lang):
    guide = item.get("guide")
    if not guide:
        return "—"
    anchor = guide["anchor"]
    if not re.fullmatch(r"[\w-]+", anchor):
        raise ValueError(f"Invalid README anchor for {name}")
    label = plain(guide[("en", "ru")[lang]])
    if not label:
        raise ValueError(f"Missing link text for {name}")
    return f"[{label}]({URL}/{name}#{anchor})"


def render(rows, lang):
    labels = (("Project", "Task", "In the README"), ("Проект", "Задача", "В README"))[lang]
    count = sum(map(len, rows.values()))
    if lang:
        noun = "проектов" if count % 100 in (11, 12, 13, 14) else {1:"проект", 2:"проекта", 3:"проекта", 4:"проекта"}.get(count % 10, "проектов")
        title = f"**Что хотите сделать?** · {count} {noun}"
    else:
        title = f"**What do you want to do?** · {count} {'project' if count == 1 else 'projects'}"
    lines = task_links(rows, lang) + [title]
    known = {name.casefold(): meta for name, meta in PROJECTS.items()}
    for key, entries in rows.items():
        if not entries:
            continue
        heading = TASKS.get(key, GROUPS[key])[lang]
        lines += ["", "<details>", f'<summary><img src="{ASSETS}/icons/{key}.svg" width="20" height="20" alt=""> &nbsp;<strong>{heading}</strong> · {len(entries)}</summary>', ""]
        sections = {s: [] for s in ASTRA_SECTIONS} if key == "astra" else {"other": []}
        for _, name, language, texts in sorted(entries, key=lambda x:(x[0],x[1].casefold())):
            item = known.get(name.casefold(), {})
            section = item.get("section", "other")
            project = f"[{name}]({URL}/{name})"
            if language != "—":
                project += f" · {language}"
            link = guide_link(name, item, lang)
            sections.get(section, sections["other"]).append(f"| {project} | {texts[lang]} | {link} |")
        for section, table in sections.items():
            if not table:
                continue
            if key == "astra":
                lines += [f"**{ASTRA_SECTIONS[section][lang]}**", ""]
            lines += ["| " + " | ".join(labels) + " |", "|---|---|---|", *table, ""]
        lines += ["</details>"]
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


BADGE_START = "<!-- stats:start -->"
BADGE_END = "<!-- stats:end -->"
# Small local SVGs use only fixed paths, fixed labels and integer values.
BADGES = {
    "projects": ("Projects", "M3 5h7l2 3h9v12H3z M3 11h18"),
    "languages": ("Languages", "M7 6l-5 6 5 6 M17 6l5 6-5 6 M14 4l-4 16"),
    "stars": ("Stars", "M12 2l3.05 6.27 6.95 1-5 4.9 1.18 6.83L12 17.76 5.82 21 7 14.17l-5-4.9 6.95-1z"),
    "releases": ("Releases", "M3 3h9l9 9-9 9-9-9Z M9 7.5a1.5 1.5 0 1 1-3 0 1.5 1.5 0 1 1 3 0"),
}


def statistics(repos, rows, release_count):
    eligible = {entry[1] for group in rows.values() for entry in group}
    items = [repo for repo in repos if repo["name"] in eligible]
    if len(items) != len(eligible) or {r["name"] for r in items} != eligible:
        raise ValueError("Inconsistent repository list")
    stars = [r["stargazers_count"] for r in items]
    if any(type(n) is not int or n < 0 for n in stars):
        raise ValueError("Invalid stargazer count")
    languages = {r["language"].strip().casefold() for r in items if r.get("language") and r["language"].strip()}
    return dict(projects=len(eligible), languages=len(languages), stars=sum(stars), releases=release_count)


def badge_svg(key, value):
    if type(value) is not int or value < 0:
        raise ValueError("Expected a non-negative badge value")
    label, path = BADGES[key]
    number = str(value)
    split = 105
    width = split + max(40, 16 + 11 * len(number))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="36" viewBox="0 0 {width} 36" role="img" aria-label="{label} {number}">
  <title>{label} {number}</title>
  <rect width="{width}" height="36" rx="8" fill="#171120"/>
  <path d="M{split} 0H{width-8}Q{width} 0 {width} 8V28Q{width} 36 {width-8} 36H{split}Z" fill="#6309D0"/>
  <rect x="0.5" y="0.5" width="{width-1}" height="35" rx="7.5" fill="none" stroke="#927ABB"/>
  <path d="{path}" transform="translate(9 9) scale(.75)" fill="none" stroke="#C9A6FF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <g font-family="Arial, Helvetica, sans-serif" fill="#FFFFFF">
    <text x="33" y="22.5" font-size="12" font-weight="600">{label}</text>
    <text x="{(split+width)/2:g}" y="23.5" font-size="16" font-weight="700" text-anchor="middle">{number}</text>
  </g>
</svg>
'''


def add_badges(text, metrics):
    assets = {}
    parts = [BADGE_START, '<p align="center">']
    for key, (label, _) in BADGES.items():
        svg = badge_svg(key, metrics[key])
        assets[ROOT / "profile" / "assets" / "stats" / (key + ".svg")] = svg
        revision = hashlib.sha256(svg.encode()).hexdigest()[:12]
        parts.append(f'  <img src="{ASSETS}/stats/{key}.svg?v={revision}" height="36" alt="{label} {metrics[key]}">')
    parts.extend(["</p>", BADGE_END])
    block = "\n".join(parts)
    if BADGE_START in text or BADGE_END in text:
        if (text.count(BADGE_START) != 1 or text.count(BADGE_END) != 1
                or text.index(BADGE_START) > text.index(BADGE_END)):
            raise ValueError("Check stats markers before updating the profile")
        return text.partition(BADGE_START)[0] + block + text.partition(BADGE_END)[2], assets
    banner = re.search(r'<p\b[^>]*>\s*<img\b[^>]*banner\.png[^>]*>\s*</p>', text, re.I)
    pos = banner.end() if banner else 0
    return text[:pos] + ("\n\n" if pos else "") + block + ("" if pos else "\n\n") + text[pos:], assets


def read_insights():
    """Only links explicitly selected by the editorial team enter the profile."""
    path = Path(__file__).with_name("insights.json")
    if not path.exists():
        return []
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError("Expected a list in scripts/insights.json")
    seen = set()
    for entry in entries:
        url = entry["url"]
        if not re.fullmatch(r"https://[A-Za-z0-9.-]+/[a-zA-Z0-9/_.%?&=+#~-]*", url):
            raise ValueError("Invalid publication URL")
        if url in seen or entry["group"] not in ("team", "media"):
            raise ValueError("Duplicate link or invalid publication group")
        seen.add(url)
        for key in ("en", "ru", "source_en", "source_ru"):
            if not isinstance(entry[key], str) or not entry[key].strip():
                raise ValueError("Missing publication field " + key)
    return entries


def insights_block(entries, lang):
    if not entries:
        return ""
    code = ("en", "ru")[lang]
    heading = ("Engineering Insights", "Инженерные публикации")[lang]
    lines = ["", "", "## " + heading, ""]
    if not lang:
        lines.extend(["All linked articles and reviews are in Russian.", ""])

    def link(item):
        title = plain(item[code])
        source = plain(item["source_" + code])
        return f"- [{title}]({item['url']}) — {source}"

    team = [link(i) for i in entries if i["group"] == "team"]
    media = [link(i) for i in entries if i["group"] == "media"]
    lines.extend(team[:3])
    for rest, titles in (
        (team[3:], ("More from NGR Softlab", "Другие материалы NGR Softlab")),
        (media, ("Expert discussions and product reviews", "Дискуссии и обзоры в СМИ")),
    ):
        if rest:
            lines += ["", "<details>", f"<summary>{titles[lang]}</summary>", "", *rest, "", "</details>"]
    return "\n".join(lines)


# The profile links open drafts in this repository only. Do not put these
# prompts in .github/ISSUE_TEMPLATE, which other repositories can inherit.
FEEDBACK = (
    (
        ("Report a broken link or catalog error", "Profile correction",
         "Page or project URL\n\nSection and language\n\nWhat is wrong?\n\nSuggested fix or working link"),
        ("Suggest an article", "Article suggestion",
         "Title and public URL\n\nAuthor or publisher and language\n\nWhat engineering problem does it address?\n\nRelated NGR Softlab project (if any)"),
        ("Share how you use a tool", "Use case",
         "Project and version\n\nWhat task were you working on?\n\nHow did you use the tool?\n\nWhat changed? An anonymized example is enough."),
    ),
    (
        ("Сообщить о битой ссылке или ошибке в каталоге", "Правка профиля",
         "Ссылка на страницу или проект\n\nРаздел и язык\n\nЧто не так?\n\nКак исправить или куда должна вести ссылка?"),
        ("Предложить статью", "Статья для профиля",
         "Название и публичная ссылка\n\nАвтор или издание и язык материала\n\nКакую инженерную задачу разбирает статья?\n\nСвязанный проект NGR Softlab, если есть"),
        ("Рассказать об использовании инструмента", "Опыт использования",
         "Проект и версия\n\nКакую задачу вы решали?\n\nКак применили инструмент?\n\nЧто изменилось? Достаточно обезличенного примера."),
    ),
)
FEEDBACK_BEGIN = "<!-- feedback:start -->"
FEEDBACK_END = "<!-- feedback:end -->"


def feedback_block(lang):
    warning = (
        "Public issue. Omit secrets, customer data and vulnerability details.",
        "Заявка будет публичной. Не указывайте секреты, данные заказчиков и детали уязвимостей.",
    )[lang]
    guide = ("README.md", "README.ru.md")[lang]
    label = ("Where to report a bug, suggest a change or get help",
             "Куда сообщить об ошибке, предложить правку или обратиться за помощью")[lang]
    link = f"{URL}/.github/blob/main/profile/community/{guide}"
    lines = [FEEDBACK_BEGIN, f"**[{label}]({link})**", "", (
        "The three links below open drafts for public issues in [NGRsoftlab/.github](" + URL + "/.github/issues).",
        "Три ссылки ниже открывают черновики публичных заявок в [NGRsoftlab/.github](" + URL + "/.github/issues).",
    )[lang], ""]
    for label, title, prompt in FEEDBACK[lang]:
        fields = "\n\n".join(f"**{line}**\n" for line in prompt.split("\n\n"))
        body = f"<!-- {warning} -->\n\n{fields}\n"
        link = f"{URL}/.github/issues/new?title={quote(title, safe='')}&body={quote(body, safe='')}"
        lines.append(f"- [{label}]({link})")
    repos = f"https://github.com/orgs/{ORG}/repositories"
    lines += ["", (
        f"**Found a bug?** Open the [project’s repository]({repos}) and check its README and Issues. Include the version, a minimal example, and the expected and actual results.",
        f"**Нашли баг?** Откройте [репозиторий проекта]({repos}) и проверьте README и Issues. Укажите версию, минимальный пример, ожидаемый и фактический результат.",
    )[lang], "", (
        "**Security** · Use the project’s private reporting channel for vulnerabilities. Keep secrets and customer data out of public issues.",
        "**Безопасность** · Об уязвимостях сообщайте только по закрытому каналу проекта. Не публикуйте секреты и данные заказчиков.",
    )[lang], FEEDBACK_END]
    return "\n".join(lines)


def update_feedback(text, lang):
    # Work after the catalog only. The English file also contains the embedded
    # Russian edition, which is rebuilt separately by embed_language().
    prefix, end, tail = text.partition(END)
    if not end:
        raise ValueError("Missing end of catalog")
    start, stop = FEEDBACK_BEGIN, FEEDBACK_END
    if start in tail or stop in tail:
        if tail.count(start) != 1 or tail.count(stop) != 1 or tail.index(start) >= tail.index(stop):
            raise ValueError("Check feedback markers")
        tail = tail.partition(start)[0] + feedback_block(lang) + tail.partition(stop)[2]
    else:
        # Migrate the original stock paragraph once. Keep any custom copy.
        heading = ("## Get involved", "## Как поучаствовать")[lang]
        note = ("<!-- Add links to published engineering articles here. -->",
                "<!-- Здесь можно добавить ссылки на опубликованные инженерные статьи. -->")[lang]
        previous = (
            "Check the project's README, license and releases before adopting it. To report a bug, include the version, a minimal example and the result you expected. For security issues, follow the project's private reporting instructions and keep sensitive details out of public issues.",
            "Перед внедрением изучите README, лицензию и релизы проекта. Если нашли ошибку, укажите версию, минимальный пример и ожидаемый результат. Об уязвимостях сообщайте по закрытым каналам, указанным в проекте. Не публикуйте конфиденциальные данные в Issues.",
        )[lang]
        if tail.count(heading + "\n") != 1:
            print("Custom footer left unchanged:", heading)
            return text
        tail = tail.replace(note + "\n\n", "", 1)
        before, _, after = tail.partition(heading + "\n")
        after = after.lstrip("\n")
        if after == previous or after.startswith(previous + "\n"):
            after = after[len(previous):]
        else:
            after = "\n\n" + after if after else "\n"
        tail = before + heading + "\n\n" + feedback_block(lang) + after
    return prefix + end + tail


CAREERS_BEGIN = "<!-- careers:start -->"
CAREERS_END = "<!-- careers:end -->"
EMPLOYER = "https://hh.ru/employer/5403296"
CAREER_EXAMPLES = (
    ("Eventra", "что-можно-проверить",
     "How can we test a SIEM using synthetic events?",
     "Как проверить SIEM на тестовых событиях?"),
    ("ldapper", "shipped-adapters",
     "How can one Go API support Active Directory, OpenLDAP and FreeIPA?",
     "Как работать с Active Directory, OpenLDAP и FreeIPA через единый API на Go?"),
    ("Allure-Hub", "подключение-gitlab-ci",
     "How can we save Allure reports from GitLab CI and compare test runs across branches?",
     "Как сохранять отчёты Allure из GitLab CI и сравнивать прогоны разных веток?"),
)


def careers_block(rows, lang):
    available = {entry[1].casefold(): entry[1] for group in rows.values() for entry in group}
    lines = [CAREERS_BEGIN, ("## Careers at NGR Softlab", "## Карьера в NGR Softlab")[lang], ""]
    examples = []
    for project, anchor, en, ru in CAREER_EXAMPLES:
        name = available.get(project.casefold())
        if name:
            examples.append(f"- {(en, ru)[lang]} → [{name}]({URL}/{name}#{anchor})")
    if examples:
        intro = ("Explore the problems our engineers work on through our open-source projects.",
                 "Познакомьтесь с задачами наших инженеров на примере открытых проектов.")[lang]
        lines += [intro, "", *examples, ""]
    jobs = ("Jobs on hh.ru", "Вакансии на hh.ru")[lang]
    about = ("About NGR Softlab", "О компании")[lang]
    lines += [f"**[{jobs}]({EMPLOYER})** · [{about}](https://www.ngrsoftlab.ru/about)", CAREERS_END]
    return "\n".join(lines)


def update_careers(text, rows, lang):
    # The inline Russian copy precedes the only catalog end marker in the English profile.
    if text.count(END) != 1:
        raise ValueError("Check catalog markers before updating careers")
    prefix, _, tail = text.partition(END)
    start, stop = CAREERS_BEGIN, CAREERS_END
    block = careers_block(rows, lang)
    if start in tail or stop in tail:
        if tail.count(start) != 1 or tail.count(stop) != 1 or tail.index(start) >= tail.index(stop):
            raise ValueError("Check careers markers")
        tail = tail.partition(start)[0] + block + tail.partition(stop)[2]
    else:
        heading = ("## Get involved\n", "## Как поучаствовать\n")[lang]
        if tail.count(heading) != 1:
            print("Custom footer left unchanged. Check careers placement.")
            return text
        tail = tail.replace(heading, block + "\n\n" + heading, 1)
    return prefix + END + tail


def update_profiles(rows, releases=(), metrics=None):
    paths = [ROOT / "profile" / name for name in ("README.md", "README.ru.md")]
    old = [p.read_text(encoding="utf-8") for p in paths]
    articles = read_insights()
    en, ru = [
        replace(text, render(rows, lang) + release_block(releases, lang) + insights_block(articles, lang))
        for lang, text in enumerate(old)
    ]
    en, ru = update_feedback(en, 0), update_feedback(ru, 1)
    en, ru = update_careers(en, rows, 0), update_careers(ru, rows, 1)
    en, ru = seasonal.apply(en, ru)
    updated = [embed_language(en, ru), ru]
    assets = {}
    if metrics is not None:
        updated[0], assets = add_badges(updated[0], metrics)
    if updated[0].count(START) != 1 or updated[0].count(END) != 1:
        raise ValueError("Ambiguous catalog markers")
    changes = {p: new for p, prev, new in zip(paths, old, updated) if prev != new}
    for path, content in assets.items():
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            changes[path] = content
    for path, content in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"{sum(map(len,rows.values()))} projects, {len(changes)} files changed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true", help="Render the bundled snapshot without network access")
    args = parser.parse_args()
    repos = seed() if args.sample else fetch()
    rows = collect(repos)
    # Complete all network reads first. A failed page must never publish a partial list.
    releases, count = ([], 0) if args.sample else release_summary(rows)
    metrics = None if args.sample else statistics(repos, rows, count)
    if metrics is not None:
        print("Profile metrics", metrics)
    print(f"{len(releases)} published releases selected")
    update_profiles(rows, releases, metrics)


if __name__ == "__main__":
    main()
