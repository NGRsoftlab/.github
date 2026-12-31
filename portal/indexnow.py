"""Notify IndexNow of editorial changes to the public NGR Engineering portal."""
import argparse
import hashlib
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree

HOST = 'ngrsoftlab.github.io'
BASE = 'https://' + HOST + '/.github/'
ENDPOINT = 'https://yandex.com/indexnow'
# Public, single-purpose verification proof for this project directory.
KEY = '5975d86952c079484c95ed13ba7301b3'
KEY_FILE = KEY + '.txt'
ALLOWED = re.compile(re.escape(BASE) + r'(?:en/)?(?:topics/[a-z0-9][a-z0-9-]*/|projects/(?:[a-z0-9]|p~[._-])[a-z0-9._-]*/)?')
MAX_PAGES = 200
LIMIT = 2_000_000


def publish_key(out):
    (out / KEY_FILE).write_bytes(KEY.encode('ascii'))


def validate(urls):
    if not {BASE, BASE+'en/'}.issubset(urls) or len(urls) > MAX_PAGES:
        raise ValueError('Unexpected sitemap size or missing homepage')
    if not all(ALLOWED.fullmatch(url) for url in urls) or len(set(urls)) != len(urls):
        raise ValueError('Unexpected or duplicate URL in portal sitemap')


def read_sitemap(xml):
    root = ElementTree.fromstring(xml)
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    if root.tag != ns+'urlset':
        raise ValueError('Expected a sitemap')
    urls = [e.findtext(ns+'loc') or '' for e in root.findall(ns+'url')]
    validate(urls)
    return urls


class Content(HTMLParser):
    """Use public headings, text, links and metadata. Ignore scripts, art and counters."""
    def __init__(self):
        super().__init__()
        self.fields, self.projects, self.canon = [], [], []
        self.main = self.title = self.skip = self.noindex = self.h1 = False
        self.project = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'link' and values.get('rel') == 'canonical':
            self.canon.append(values.get('href'))
        if tag == 'meta':
            if values.get('name') == 'description':
                self.fields.append(values.get('content'))
            if values.get('name') == 'robots' and 'noindex' in values.get('content','').lower():
                self.noindex = True
        if tag == 'title':
            self.title = True
        if tag == 'main':
            self.main = True
        if tag in ('svg','script','style','data'):
            self.skip = True
        if self.main and not self.skip:
            if tag == 'h1':
                self.h1 = True
            if tag == 'article' and 'static' in values.get('class','').split():
                self.project = []
            if tag == 'a' and 'href' in values:
                self.add(values['href'])

    def handle_endtag(self, tag):
        if tag in ('svg','script','style','data'):
            self.skip = False
        if tag == 'title':
            self.title = False
        if tag == 'main':
            self.main = False
        if tag == 'article' and self.project is not None:
            self.projects.append(self.project)
            self.project = None

    def handle_data(self, data):
        if not self.skip and (self.main or self.title) and data.strip():
            self.add(' '.join(data.split()))

    def add(self, value):
        (self.project if self.project is not None else self.fields).append(value)


def digest(url, raw):
    doc = Content()
    doc.feed(raw.decode('utf-8'))
    doc.close()
    if doc.canon != [url] or not doc.h1 or doc.noindex or doc.main:
        raise ValueError(f'Check canonical, indexability and content of {url}')
    data = json.dumps([doc.fields, sorted(doc.projects)], ensure_ascii=False)
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


class RefuseRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(url, data=None):
    if data is not None and url != ENDPOINT:
        raise ValueError('Wrong endpoint')
    headers = {'User-Agent':'NGRsoftlab-Pages-IndexNow/1.0'}
    if data is not None:
        headers['Content-Type'] = 'application/json; charset=utf-8'
    req = Request(url, data=data, headers=headers)
    with build_opener(RefuseRedirects()).open(req, timeout=15) as result:
        body = result.read(LIMIT+1)
        if len(body) > LIMIT:
            raise ValueError('Response too large')
        return result.status, body


def get(url):
    for delay in (0, 5, 15):
        if delay:
            time.sleep(delay)
        try:
            status, body = request(url)
            if status != 200:
                raise ValueError(f'HTTP {status} on {url}')
            return body
        except (URLError, TimeoutError):
            if delay == 15:
                raise


def snapshot(fetch=get):
    if fetch(BASE+KEY_FILE) != KEY.encode('ascii'):
        raise ValueError('Wrong public key file. Check Deploy NGR Engineering.')
    urls = read_sitemap(fetch(BASE + 'sitemap.xml'))
    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(zip(urls, pool.map(lambda url: digest(url,fetch(url)),urls)))


def plan(old, current):
    validate(current)
    if old is None:
        return []
    validate(old)
    if not all(isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v) for v in old.values()):
        raise ValueError('Invalid previous state')
    return sorted(url for url in set(old)|set(current) if old.get(url)!=current.get(url))


def confirm_removed(url):
    try:
        status, _ = request(url)
    except HTTPError as exc:
        if exc.code in (404,410):
            return
        raise
    raise ValueError(f'Not a confirmed removal: {url} HTTP {status}. Check the sitemap.')


def notify(urls):
    if not urls or len(urls)>2*MAX_PAGES or not all(ALLOWED.fullmatch(u) for u in urls):
        raise ValueError('Invalid IndexNow batch')
    payload = dict(host=HOST, key=KEY, keyLocation=BASE+KEY_FILE, urlList=urls)
    status, _ = request(ENDPOINT, json.dumps(payload).encode('utf-8'))
    if status not in (200, 202):
        raise ValueError(f'Unexpected HTTP {status}')
    return status


def report(lines):
    print('\n'.join(lines))
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as out:
            out.write('\n\n'.join(lines)+'\n')


def run(path, send=False):
    old = json.loads(path.read_text(encoding='utf-8')) if path.exists() else None
    current = snapshot()
    urls = plan(old, current)
    lines = ['## IndexNow · NGR Softlab', f'Проверено страниц — {len(current)}. Изменений — {len(urls)}.']
    if old is None:
        lines.append('Первый запуск или нет сохранённой истории. Отправки нет.')
    elif not urls:
        lines.append('Содержимое не изменилось. Отправки нет.')
    for url in urls:
        state = 'Новая' if url not in old else 'Удалена' if url not in current else 'Обновлена'
        lines.append(f'{state} · {url}')
    if not send:
        report(lines+['Предпросмотр. Ничего не отправлено, история не изменена.'])
        return
    if urls:
        try:
            for url in urls:
                if url not in current:
                    confirm_removed(url)
            code = notify(urls)
        except HTTPError as exc:
            report(lines+[f'HTTP {exc.code}. История не обновлена. Проверьте ключ и ограничения API.'])
            raise
        lines.append('HTTP 200 · Уведомление принято.' if code==200 else
                     'HTTP 202 · Уведомление принято, ключ ожидает проверки.')
        lines.append('Ответ API не подтверждает индексацию страниц.')
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(current, sort_keys=True),encoding='utf-8')
    if old != current and os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
            print('save_state=yes', file=out)
    report(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--send',action='store_true',help='Opt in to notifications and save history')
    run(Path('.indexnow/state.json'), parser.parse_args().send)
