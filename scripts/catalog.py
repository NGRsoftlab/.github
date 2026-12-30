"""Refresh both catalogs and embed the Russian edition in the profile. Requires Python 3.10+ and no packages."""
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
