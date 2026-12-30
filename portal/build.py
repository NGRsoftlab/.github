"""Generate one portable static index from public profile sources. Python 3.10+."""
import argparse
import base64
import html
import json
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


def render(data):
    page=(HERE/'template.html').read_text(encoding='utf-8')
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    safe=raw.replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    for key,filename in [('LOGO','logo.png'),('CYR','fonts/manrope-cyrillic-wght-normal.woff2'),('LAT','fonts/manrope-latin-wght-normal.woff2')]:
        page=page.replace('%%'+key+'%%',base64.b64encode((HERE/filename).read_bytes()).decode())
    ofl=(HERE/'fonts/OFL.txt').read_text(encoding='utf-8')
    page=page.replace('%%LICENSE%%',html.escape(ofl)).replace('%%ART%%',(HERE/'core.svg').read_text(encoding='utf-8'))
    if page.count('%%DATA%%')!=1: raise ValueError('Missing data slot')
    return page.replace('%%DATA%%',safe)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--snapshot',type=Path,help='Optional public org repository list in JSON')
    args.add_argument('--out',type=Path,default=ROOT/'_site')
    opts=args.parse_args()
    repos=json.loads(opts.snapshot.read_text(encoding='utf-8')) if opts.snapshot else c.fetch()
    data=package(repos)
    page=render(data)
    opts.out.mkdir(exist_ok=True,parents=True)
    (opts.out/'index.html').write_text(page,encoding='utf-8')
    print({k:len(v) if type(v) is list else v for k,v in data.items()})
