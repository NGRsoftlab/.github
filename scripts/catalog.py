"""Generate only the marked catalog blocks. Requires Python 3.10+ and no packages."""
from pathlib import Path
import argparse
import hashlib
import json
import re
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


def fetch():
    repos = []
    for page in range(1, 101):
        url = (f"https://api.github.com/orgs/{ORG}/repos?type=public&sort=full_name"
               f"&direction=asc&per_page=100&page={page}")
        request = Request(url, headers={"Accept": "application/vnd.github+json",
                                        "User-Agent": "NGR-profile-catalog"})
        with urlopen(request, timeout=30) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise ValueError("Unexpected GitHub response")
        repos.extend(batch)
        if len(batch) < 100:
            return repos
    raise ValueError("Unexpected pagination depth")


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


def render(rows, lang):
    labels = [("Project", "Purpose", "Language"), ("Проект", "Назначение", "Язык")][lang]
    count = sum(map(len, rows.values()))
    if lang:
        noun = "проектов" if count % 100 in (11, 12, 13, 14) else {1:"проект", 2:"проекта", 3:"проекта", 4:"проекта"}.get(count % 10, "проектов")
        lines = [f"**{count} {noun}** · Раскройте раздел, чтобы выбрать инструмент."]
    else:
        lines = [f"**{count} {'project' if count == 1 else 'projects'}** · Expand a section to explore the tools."]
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", action="store_true", help="Render the bundled snapshot without network access")
    args = parser.parse_args()
    rows = collect(seed() if args.sample else fetch())
    changes = {}
    for lang, filename in enumerate(("README.md", "README.ru.md")):
        path = ROOT / "profile" / filename
        old = path.read_text(encoding="utf-8")
        new = replace(old, render(rows, lang))
        if new != old:
            changes[path] = new
    for path, content in changes.items():
        path.write_text(content, encoding="utf-8")
    print(f"{sum(map(len,rows.values()))} projects, {len(changes)} files changed")


if __name__ == "__main__":
    main()
