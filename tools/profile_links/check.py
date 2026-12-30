"""Read-only checks for the two NGR profile READMEs. Python 3.10+, standard library."""
from __future__ import annotations

import html
import os
import re
import sys
import time
import zlib
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from difflib import get_close_matches
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, unquote, urldefrag, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
FILES = ("profile/README.md", "profile/README.ru.md")
HOSTS = {"github.com", "raw.githubusercontent.com", "ngrsoftlab.ru",
         "www.ngrsoftlab.ru", "www.anti-malware.ru", "anti-malware.ru",
         "cisoclub.ru", "www.cisoclub.ru"}
LIMIT = 5 * 1024 * 1024
# Inline Markdown and HTML emitted by scripts/catalog.py and scripts/seasonal.py.
LINK = re.compile(r"""\]\(<?([^\s)<>]+)>?(?:\s+"[^"]*")?\)|\b(?:src|href)\s*=\s*["']([^"']+)["']|<(https?://[^\s>]+)>""",re.I)


def extract(root):
    found = defaultdict(list)
    guides = ("profile/community/README.md", "profile/community/README.ru.md")
    paths = FILES + guides if (root/"profile/community").is_dir() else FILES
    for path in paths:
        count = 0
        for line, text in enumerate((root/path).read_text(encoding="utf-8").splitlines(),1):
            for m in LINK.finditer(text):
                url = html.unescape(next(x for x in m.groups() if x))
                found[url].append((path,line))
                count += 1
        if not count:
            raise ValueError(f"No profile links found in {path}")
    return found


def allowed(url):
    # Profile links point to the portal and its localized project catalog.
    if url in (
        "https://ngrsoftlab.github.io/.github/",
        "https://ngrsoftlab.github.io/.github/?lang=ru",
        "https://ngrsoftlab.github.io/.github/?lang=en",
        "https://ngrsoftlab.github.io/.github/?lang=ru#projects",
        "https://ngrsoftlab.github.io/.github/?lang=en#projects",
    ):
        return True
    # Only the public employer page is linked. Keep other hh.ru paths out of scope.
    if url in ("https://hh.ru/employer/5403296", "https://hh.ru/employer/5403296/"):
        return True
    try:
        p = urlsplit(url)
        return (p.scheme == "https" and p.netloc.lower() in HOSTS
                and not any(ch.isspace() or ord(ch)<32 for ch in url)
                and "\\" not in url)
    except ValueError:
        return False


class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise HTTPError(req.full_url, 403, "Redirect outside allowed sites", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Headings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.readme = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'article' and 'markdown-body' in (values.get('class') or '').split():
            self.readme = True
        for key in ('id', 'name') if tag == 'a' else ('id',):
            if values.get(key):
                self.ids.add(values[key])


@dataclass
class Result:
    state: str
    reason: str
    ids: set | None = None
    readme: bool = False


def png_valid(data):
    # Reject text saved as .png, broken CRCs and truncated images, without decoding pixels.
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        return False
    pos = 8
    has_data = False
    while pos+12 <= len(data):
        size = int.from_bytes(data[pos:pos+4],"big")
        end = pos+8+size
        tag = data[pos+4:pos+8]
        if pos == 8 and (tag != b'IHDR' or size != 13):
            return False
        if end+4 > len(data) or zlib.crc32(data[pos+4:end]) != int.from_bytes(data[end:end+4],"big"):
            return False
        if tag == b'IDAT' and size:
            has_data = True
        if tag == b'IEND':
            return size == 0 and has_data
        pos = end+4
    return False


def inspect_body(url, data, mime, final):
    p = urlsplit(url)
    if not data or len(data)>LIMIT:
        return Result("warn", "Пустой ответ или размер более 5 МиБ")
    if urlsplit(final).path in ("/login","/signin") or (p.path.strip("/") and not urlsplit(final).path.strip("/")):
        return Result("warn", "Перенаправление на вход или главную страницу")
    if p.hostname == "raw.githubusercontent.com":
        if mime == "text/html":
            return Result("warn", "Вместо файла получена HTML-страница")
        if p.path.lower().endswith(".png"):
            if not png_valid(data):
                return Result("error", "Повреждён PNG или файл сохранён как текст")
        elif p.path.lower().endswith(".svg"):
            try:
                if ElementTree.fromstring(data).tag.split("}")[-1] != "svg":
                    raise ValueError()
            except (ValueError, ElementTree.ParseError, LookupError):
                return Result("error", "Некорректный SVG")
    elif mime == "text/html":
        text = data.decode("utf-8", "replace")
        if re.search(r'<title[^>]*>\s*(Just a moment|Access denied|Captcha|Checking your browser|Attention Required)',text,re.I):
            return Result("warn", "Сайт запросил дополнительную проверку")
        if p.hostname == "ngrsoftlab.github.io":
            parser = Headings()
            parser.feed(text)
            if "projects" not in parser.ids:
                return Result("error", "На портале нет каталога проектов")
            return Result("ok", "Доступно", parser.ids)
        if p.hostname == "github.com":
            parser = Headings()
            parser.feed(text)
            return Result("ok", "Доступно", parser.ids, parser.readme)
    elif p.hostname in ("github.com", "ngrsoftlab.github.io"):
        return Result("warn", "Вместо страницы GitHub получен другой формат")
    return Result("ok", "Доступно")


def fetch(url, opener=None, pause=time.sleep):
    if not allowed(url):
        return Result("warn", "Адрес вне списка разрешённых сайтов")
    client = opener or build_opener(SafeRedirect())
    previous = None
    target = quote(url, safe=":/?%&=+@!$'()*,-._~;")
    for attempt in range(2):
        try:
            request = Request(target, headers={"User-Agent":"NGRsoftlab-profile-links/1.0"})
            with client.open(request,timeout=12) as response:
                data = response.read(LIMIT+1)
                result = inspect_body(url, data, response.headers.get_content_type(), response.geturl())
            if result.state != "error" or attempt:
                return result
        except HTTPError as exc:
            code = exc.code
            exc.close()
            if code in (404,410) and attempt and previous == code:
                return Result("error", f"HTTP {code} при двух запросах")
            if code not in (404,410,500,502,503,504) or attempt:
                return Result("warn", f"HTTP {code}, требуется ручная проверка")
            previous = code
        except (OSError, HTTPException, ValueError, UnicodeError) as exc:
            if attempt:
                return Result("warn", "Нет надёжного ответа: " + type(exc).__name__)
            previous = None
        if not attempt:
            pause(2)


def evaluate(url, response):
    if response.state != "ok":
        return response
    frag = unquote(urlsplit(url).fragment)
    if not frag:
        return response
    if response.ids is None:
        return Result("warn","Якорь за пределами проверяемых README")
    if frag in response.ids or ("user-content-" + frag) in response.ids:
        return Result("ok","Раздел найден")
    if not response.readme:
        return Result("warn","GitHub не показал содержимое README")
    candidates = sorted(i.removeprefix('user-content-') for i in response.ids if i.startswith('user-content-'))
    hint = get_close_matches(frag,candidates,n=1,cutoff=.68)
    extra = " Ближайший заголовок: #" + hint[0][:100] if hint else ""
    return Result("error","Раздел README не найден." + extra)


def drafts(url):
    query = parse_qs(urlsplit(url).query)
    if all(len(query.get(k,[]))==1 and query[k][0].strip() for k in ("body","title")):
        return Result("draft","Проверены поля title и body без отправки")
    return Result("error","Нет заголовка или текста черновика Issue")


def audit(found, getter=fetch):
    pages, results = defaultdict(list), {}
    for url in found:
        if not allowed(url):
            results[url] = Result("warn","Адрес вне списка разрешённых HTTPS-сайтов")
        elif urlsplit(url).path.endswith("/issues/new") and urlsplit(url).hostname == "github.com":
            results[url] = drafts(url)
        else:
            pages[urldefrag(url).url].append(url)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for page,response in zip(pages,pool.map(getter,pages)):
            for url in pages[page]:
                results[url] = evaluate(url,response)
    return results, len(pages)


def clean(text):
    return html.escape(re.sub(r"[\r\n`|\x00-\x1f]"," ",text))[:350]


def display(url):
    # Do not publish query strings in the report.
    return url.split("?",1)[0]


def report(found,results,page_count):
    counts=Counter(r.state for r in results.values())
    lines=["# Проверка ссылок NGR Softlab", "",
           f"Проверены обе версии профиля и доступные памятки в `profile/community/`. Уникальных адресов — {len(results)}, страниц и файлов для загрузки — {page_count}.",
           "", "| Проверка | Количество |","|---|---:|",
           f"| Успешно | {counts['ok']} |", f"| Ошибки | {counts['error']} |",
           f"| Нужна ручная проверка | {counts['warn']} |",
           f"| Черновики Issues, только формат | {counts['draft']} |","",
           "Переходы к разделам README входят в общее количество. Каждый адрес учитывается один раз для обеих языковых версий.",""]
    for state,title in (("error","Ошибки"),("warn","Проверить вручную")):
        bad=[url for url in results if results[url].state==state]
        if bad:
            lines += ["## "+title,"","| Адрес | Где встречается | Причина |","|---|---|---|"]
            for u in sorted(bad):
                refs=", ".join(f"{p}:{n}" for p,n in found[u])
                lines.append(f"| `{clean(display(u))}` | {refs} | {clean(results[u].reason)} |")
            lines.append("")
    lines += ["## Где исправлять","",
              "- Ссылки на примеры и разделы README — `GUIDES` в `scripts/catalog.py` и поле `guide.anchor` в `scripts/projects.json`.",
              "- Статьи и обзоры — `scripts/insights.json`. Проверьте адрес в браузере перед заменой.",
              "- Изображения — `profile/assets/` и настройки в `scripts/seasons.json`. Для PNG проверяются сигнатура, структура и контрольные суммы блоков.",
              "- Сгенерированные строки README обновляются при сборке каталога. Исправляйте источник ссылки.",""]
    return "\n".join(lines)


def main(root=ROOT):
    found = extract(root)
    results, page_count = audit(found)
    body = report(found,results,page_count)
    print(body)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf-8") as file:
            file.write(body)
    if os.getenv("GITHUB_ACTIONS")=="true":
        for u,r in results.items():
            if r.state in ("error","warn"):
                path,line = found[u][0]
                level = "error" if r.state=="error" else "warning"
                message=clean(r.reason+" "+display(u)).replace("%","%25")
                print(f"::{level} file={path},line={line}::{message}")
    return int(any(r.state=="error" for r in results.values()))


if __name__=="__main__":
    sys.exit(main())
