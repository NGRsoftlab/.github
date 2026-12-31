"""Generate localized static pages and social previews from public profile sources. Python 3.10+."""
import argparse
import os
import shutil
import subprocess
import tempfile
import base64
import html
import json
import hashlib
import struct
import re
import sys
from pathlib import Path
from datetime import date
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from scripts import catalog as c
from portal import seo, indexnow, project_pages

def decode(s):
    return html.unescape(s).strip()


def metadata(repos):
    rows = c.collect(repos)
    entries = {r["name"]:r for r in repos}
    result = []
    for key, group in rows.items():
        for _, name, language, texts in group:
            item = entries[name]
            if name in ('.','..') or item['private'] or item['fork'] or item['visibility']!='public':
                raise ValueError('Unsafe repository')
            stars, forks = item['stargazers_count'],item['forks_count']
            if any(type(n) is not int or n<0 for n in (stars,forks)):
                raise ValueError('Invalid statistics')
            guide = c.PROJECTS.get(name,{}).get("guide")
            if guide and not re.fullmatch(r"[\w-]+",guide["anchor"]):
                raise ValueError("Invalid guide")
            result.append(dict(name=name,lang=decode(language),group=key,ru=decode(texts[1]),en=decode(texts[0]),
                               route=seo.suffix(item),license=(item.get('license') or {}).get('spdx_id'),
                               guide=guide,stars=stars,forks=forks,updated=date.fromisoformat(item['pushed_at'][:10]).isoformat() if item.get('pushed_at') else ''))
    if not result:
        raise ValueError('No projects')
    return sorted(result,key=lambda p:(-p['stars'],p['name'].lower()))


def releases(english):
    text = english.split('<!-- inline-en:start -->')[-1]
    result = []
    for name,tag,url,stamp in re.findall(r'^\| \[([\w.-]+)\]\([^)]*\) \| \[([^\]]+)\]\(([^)]+)\) \| (\d{4}-\d{2}-\d{2}) \|$',text,re.M):
        if not url.startswith(c.URL+'/'+name+'/releases/tag/') or urlsplit(url).netloc!='github.com':
            raise ValueError('Unexpected release URL')
        result.append(dict(name=name,tag=decode(tag),url=url,date=date.fromisoformat(stamp).isoformat()))
    if '## Latest releases' in text and not result:
        raise ValueError('Could not read published releases')
    return result[:5]


def discussions(english,russian):
    result={}
    for lang,text in [('ru',russian),('en',english.split('<!-- inline-en:start -->')[-1])]:
        if '<!-- discussions:start -->' not in text:continue
        chunk=text.split('<!-- discussions:start -->',1)[1].split('<!-- discussions:end -->',1)[0]
        matches=re.findall(r'^- \[(.+?)\]\(https://github.com/orgs/NGRsoftlab/discussions/([1-9][0-9]*)\) · (.+)$',chunk,re.M)
        if not matches:raise ValueError('Unexpected Discussions format')
        for title,n,stamp in matches:
            row=result.setdefault(n,dict(number=n))
            row[lang]=decode(title)
            row[lang+'Date']=stamp
    if any('ru' not in r or 'en' not in r for r in result.values()):
        raise ValueError('Missing discussion translation')
    return list(result.values())


def package(repos):
    en,ru=[(ROOT/'profile'/name).read_text(encoding="utf-8") for name in ('README.md','README.ru.md')]
    total = ET.parse(ROOT/'profile/assets/stats/releases.svg').getroot().attrib['aria-label']
    items=metadata(repos)
    names={x['name'] for x in items}
    return dict(projects=items, releases=[r for r in releases(en) if r['name'] in names],
                total=int(re.fullmatch(r'Releases (\d+)',total)[1]),
                articles=c.read_insights(), talks=discussions(en,ru))


BASE_URL = 'https://ngrsoftlab.github.io/.github/'
LANGUAGES = {
    'ru': {
        'LANG': 'ru', 'LOCALE': 'ru_RU', 'URL': BASE_URL,
        'TITLE': 'NGR Softlab Engineering · Открытые разработки',
        'DESCRIPTION': 'Открытые инструменты NGR Softlab для ИБ, тестирования и автоматизации инфраструктуры. Поиск по задачам и языкам, релизы и инженерные статьи.',
        'ALT': 'NGR Softlab Engineering — открытые инструменты для ИБ, тестирования и автоматизации инфраструктуры.',
        'NOSCRIPT': 'Для поиска по проектам включите JavaScript или откройте',
    },
    'en': {
        'LANG': 'en', 'LOCALE': 'en_US', 'URL': BASE_URL + 'en/',
        'TITLE': 'NGR Softlab Engineering · Open source projects',
        'DESCRIPTION': 'Explore open source tools for cybersecurity, testing and infrastructure automation. Find projects by task or language, browse releases and read engineering articles.',
        'ALT': 'NGR Softlab Engineering — open source tools for cybersecurity, testing and infrastructure automation.',
        'NOSCRIPT': 'Enable JavaScript to search projects or visit',
    },
}


def card(lang):
    """Use a fresh image address when the artwork changes, independent of catalog updates."""
    png = (HERE / f'share-{lang}.png').read_bytes()
    return image_file(lang, png)


def image_file(lang, png):
    if (png[:8] != bytes.fromhex('89504e470d0a1a0a') or png[12:16] != b'IHDR'
            or struct.unpack('>II', png[16:24]) != (1200, 630)
            or not png.endswith(bytes.fromhex('49454e44ae426082'))):
        raise ValueError(f'Invalid 1200 by 630 share card for {lang}')
    version = hashlib.sha256(png).hexdigest()[:12]
    return f'share-{lang}-{version}.png', png


def verification_files(source, out):
    """Copy genuine-format Search Console files byte-for-byte, never arbitrary HTML."""
    for path in source.glob('google*.html'):
        if (path.is_symlink() or not path.is_file() or path.stat().st_size > 512
                or not re.fullmatch(r'google[A-Za-z0-9_-]+[.]html', path.name)):
            raise ValueError(f'Check original Google verification filename: {path.name}')
        body = path.read_bytes()
        expected = ('google-site-verification: ' + path.name).encode('ascii')
        if body not in (expected, expected+b'\n', expected+b'\r\n'):
            raise ValueError(f'Upload the original Google verification file unchanged: {path.name}')
        (out / path.name).write_bytes(body)


def legacy_access_links(data, out):
    """Keep bookmarks usable without assigning the old URL to either new guide."""
    current = seo.groups(data)
    for lang, info in LANGUAGES.items():
        home = info['URL']
        target = out / home.removeprefix(BASE_URL) / 'topics' / 'ldap-ssh'
        target.mkdir(exist_ok=True, parents=True)
        title = 'Руководства по LDAP и SSH' if lang == 'ru' else 'LDAP and SSH guides'
        items = [seo.link(home+seo.suffix(k), seo.TOPICS[k][lang]['title']+' →')
                 for k in ('ldap','ssh') if k in current]
        items.append(seo.link(home+'#projects','Каталог проектов' if lang=='ru' else 'Project catalog'))
        page = f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,follow">
<title>{title} · NGR Softlab</title>
<style>body{{margin:10vh auto;padding:24px;max-width:680px;background:#0e0d15;color:#faf8ff;font:17px/1.5 system-ui}}
a{{display:block;background:#191626;padding:20px;margin:12px 0;border-radius:12px;color:#ceb0ff}}a:hover{{color:white}}</style>
</head><body><main>NGR SOFTLAB ENGINEERING<h1>{title}</h1>{''.join(items)}</main></body></html>'''
        (target/'index.html').write_text(page, encoding='utf-8')


def cover_job(lang, group):
    if isinstance(group, dict):
        kind = ('ПРОЕКТ' if lang == 'ru' else 'PROJECT') + '  /  ' + group['lang'].upper()
        return dict(lang=lang, kind=kind, title=group['name'], body=group[lang],
                    svg=project_pages.illustration(group))
    topic = seo.TOPICS[group]
    return dict(lang=lang, kind='РУКОВОДСТВО' if lang == 'ru' else 'GUIDE',
                title=topic[lang]['title'], body=seo.tools_label(group), svg='')


def covers(data, out):
    """Make share images offline. Keep the two original cards if no browser is available."""
    browser = os.environ.get('NGR_CHROME') or shutil.which('google-chrome') or shutil.which('chromium')
    jobs = [(url, cover_job(lang, group)) for lang, group, url in seo.pages(data, LANGUAGES) if group]
    if not jobs:
        return {}
    if not browser or not shutil.which('node'):
        print('::warning::Chrome or Node unavailable. Using default share images.')
        return {}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['node', HERE/'covers.mjs', browser, tmp], check=True, timeout=120,
                           env={k: v for k,v in os.environ.items() if k in ('PATH','HOME','LANG','TMPDIR')},
                           input=json.dumps([job for url,job in jobs]).encode())
            images = {}
            for i, (url, job) in enumerate(jobs):
                name, png = image_file(job['lang'], (Path(tmp)/f'{i}.png').read_bytes())
                (out/name).write_bytes(png)
                images[url] = BASE_URL + name
            print(f'Generated {len(images)} page previews')
            return images
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        print(f'::warning::Using default share images. {err}')
        return {}


def publish(data, out, *, previews=False):
    """Emit only active collections. Pages uploads a fresh directory on each run."""
    out.mkdir(exist_ok=True, parents=True)
    for lang in LANGUAGES:
        filename, png = card(lang)
        (out / filename).write_bytes(png)
    images = covers(data, out) if previews else {}
    for lang, group, url in seo.pages(data, LANGUAGES):
        target = out / url.removeprefix(BASE_URL)
        target.mkdir(exist_ok=True, parents=True)
        (target / 'index.html').write_text(render(data, lang, group, images.get(url)), encoding='utf-8')
    legacy_access_links(data, out)
    verification_files(HERE, out)
    indexnow.publish_key(out)
    (out / 'sitemap.xml').write_bytes(seo.sitemap(data, LANGUAGES))


def safe_json(data):
    raw = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return raw.replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026')


def render(data, lang='ru', group=None, image=None):
    page = (HERE / 'template.html').read_text(encoding='utf-8')
    localized = {key: dict(info, IMAGE=BASE_URL + card(key)[0]) for key, info in LANGUAGES.items()}
    fields = dict(localized[lang], SOCIAL_TITLE='NGR Softlab Engineering')
    items = data.get('projects', [])
    project = isinstance(group, dict)
    if project:
        title = group['name'] + ' · NGR Softlab'
        fields.update(TITLE=title, SOCIAL_TITLE=title, DESCRIPTION=group[lang],
                      URL=fields['URL'] + seo.suffix(group))
        page = page.split('<body', 1)[0] + '%%PROJECT_BODY%%'
        css = (HERE / 'project.css').read_text(encoding='utf-8')
        page = page.replace('</style>', css + '</style>', 1)
    elif group:
        topic = seo.TOPICS[group][lang]
        title, description = topic['title'], topic['intro']
        fields.update(TITLE=title+' · NGR Softlab', SOCIAL_TITLE=title+' · NGR Softlab',
                      URL=fields['URL']+seo.suffix(group), DESCRIPTION=description)
        items = [p for p in items if p['group'] == seo.category(group) and p['name'] in seo.names_for(group)]
        page = page.split('<body', 1)[0] + seo.topic_body(group, data, items, LANGUAGES, lang)
    else:
        if page.count('%%DATA%%') != 1:
            raise ValueError('Missing data slot')
    if image:
        fields.update(IMAGE=image, ALT=fields['SOCIAL_TITLE'])
    slots = {key: html.escape(value, quote=True) for key, value in fields.items()}
    if not group:
        slots.update(seo.static_content(data, lang, LANGUAGES))
        slots.update(DATA=safe_json(data), LOCALIZED=safe_json(localized),
                     ART=(HERE/'core.svg').read_text(encoding='utf-8'))
    if project:
        schema = safe_json(project_pages.schema(fields, group))
    else:
        schema = safe_json(seo.article(fields, items)) if group else seo.structured(fields, items)
    slots.update(SCHEMA=schema, ALTERNATES=seo.alternates(LANGUAGES, group))
    for key, filename in [('LOGO','logo.png'), ('CYR','fonts/manrope-cyrillic-wght-normal.woff2'),
                          ('LAT','fonts/manrope-latin-wght-normal.woff2')]:
        slots[key] = base64.b64encode((HERE/filename).read_bytes()).decode()
    slots['LICENSE'] = html.escape((HERE/'fonts/OFL.txt').read_text(encoding='utf-8'))
    if project:
        slots['PROJECT_BODY'] = project_pages.body(group, data, LANGUAGES, lang, slots)
    # Never treat descriptions or titles from GitHub as a second template.
    return re.sub(r'%%([A-Z_]+)%%', lambda match: slots[match[1]], page)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--snapshot',type=Path,help='Optional public org repository list in JSON')
    args.add_argument('--out',type=Path,default=ROOT/'_site')
    opts=args.parse_args()
    repos=json.loads(opts.snapshot.read_text(encoding='utf-8')) if opts.snapshot else c.fetch()
    data=package(repos)
    publish(data, opts.out, previews=True)
    print({k:len(v) if type(v) is list else v for k,v in data.items()})
