"""Public portfolio and Discussions snapshots. Run from NGRsoftlab/.github."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from scripts import catalog
from tools.discussions import monitor

class Community(monitor.Listing):
    """Use only the results list. Ignore pins, bodies, author names and titles."""
    def __init__(self):
        super().__init__('all')
        self.path = monitor.ROOT
        self.votes = None

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag,attrs)
        if not self.results:
            return
        a = dict(attrs)
        if tag == 'button':
            count = re.fullmatch(r'Upvote: ([0-9,]+)',a.get('aria-label',''))
            if count:
                self.votes = int(count[1].replace(',',''))
        if tag == 'a' and a.get('data-hovercard-type') == 'discussion':
            self.rows[-1]['votes'], self.votes = self.votes, None
        if tag == 'a' and self.rows:
            link = urlsplit(a.get('href','')).path
            category = re.fullmatch(self.path+r'/categories/([a-z0-9_-]+)', link)
            if category and a.get('aria-label','').endswith('(category)'):
                self.rows[-1]['group'] = category[1]

    def snapshot(self):
        if not (self.selected and self.results and self.filters == {'sort:date_created'}):
            raise ValueError('Unexpected Discussions view')
        if bool(self.rows) == bool(self.empty):
            raise ValueError('Incomplete public list')
        data = {}
        for r in self.rows:
            data[str(r['number'])] = dict(group=r['group'],date=r['date'].date().isoformat(),
                                           comments=r['comments'],votes=r['votes'])
        return data


def discussions(read=monitor.download):
    found={}
    for n in range(1,21):
        parser=Community()
        parser.feed(read(monitor.BASE+'?discussions_q=sort%3Adate_created'+('&page='+str(n) if n>1 else '')))
        parser.close()
        rows=parser.snapshot()
        if found.keys() & rows.keys():
            raise ValueError("Repeated discussion page")
        found.update(rows)
        if not parser.more:
            return found
    raise ValueError("More than 20 pages")


def projects(repos):
    names={entry[1] for group in catalog.collect(repos).values() for entry in group}
    data={}
    for repo in repos:
        if repo['name'] not in names:
            continue
        if repo['private'] or repo['visibility']!='public' or repo['fork']:
            raise ValueError('Conflicting metadata')
        stars,forks=repo['stargazers_count'],repo['forks_count']
        if any(type(x) is not int or x<0 for x in (stars,forks)):
            raise ValueError('Invalid counter')
        data[repo['name']] = dict(stars=stars,forks=forks,language=repo.get('language') or '—')
    if not data or set(data)!=names:
        raise ValueError('Missing projects')
    return data


def profile_counts():
    svg=ET.parse(ROOT/'profile/assets/stats/releases.svg')
    count=int(re.fullmatch(r'Releases (\d+)',svg.getroot().attrib['aria-label'])[1])
    text=(ROOT/'profile/README.ru.md').read_text(encoding='utf-8')
    table=text.split('<!-- activity:start -->')[1].split('<!-- activity:end -->')[0]
    months=[[m,int(a),int(c)] for m,a,c in re.findall(r'^\| ([а-яё]+ \d{4}) \| (\d+) \| (\d+) \|$',table,re.M)]
    if len(months)!=12:
        raise ValueError('Unexpected activity table')
    return count,months


def snapshot():
    result=dict(at=datetime.now(timezone.utc).isoformat(timespec='seconds'),repos=projects(catalog.fetch()))
    warnings=[]
    for field, read in [('topics',discussions),('pending',lambda:len(monitor.listing(monitor.QA)))]:
        try:
            result[field]=read()
        except (ValueError, KeyError, TypeError, OSError, IndexError, AttributeError) as err:
            warnings.append(field + ' (' + type(err).__name__ + ')')
    try:
        result['releases'],result['months']=profile_counts()
    except (ValueError, KeyError, TypeError, OSError, IndexError, AttributeError, ET.ParseError):
        warnings.append('profile')
    for warning in warnings:
        print('::warning::Missing report field ' + warning)
    return result


def merge(seed,previous,current):
    times={}
    for point in seed+previous+[current]:
        date=datetime.fromisoformat(point['at'])
        if date.tzinfo is None or not point['repos']:
            raise ValueError('Invalid snapshot')
        if any(not re.fullmatch(r'[A-Za-z0-9_.-]+',n) or n in ('.','..') for n in point['repos']):
            raise ValueError('Invalid repository name')
        times[date]=point
    return [times[k] for k in sorted(times)[-120:]]


def summary(items):
    last=items[-1]
    repos=last['repos']
    leaders=sorted(repos,key=lambda n:(-repos[n]['stars'],n.lower()))[:5]
    lines=['## NGR Softlab · GitHub Analytics','',last['at'][:16].replace('T',' ')+' UTC','',
           '| Показатель | Сейчас | Изменение |','| --- | ---: | ---: |']
    def total(row,key):
        if key=='projects':
            return len(row['repos'])
        if key in ['stars','forks']:
            return sum(r[key] for r in row['repos'].values())
        if key=='topics':
            return len(row[key]) if key in row else None
        if key in ['votes','comments']:
            if 'topics' not in row or any(t[key] is None for t in row['topics'].values()):
                return None
            return sum(t[key] for t in row['topics'].values())
        return row.get(key)
    for k,label in [('projects','Проекты'),('stars','Звёзды'),('forks','Форки'),('releases','Релизы по профилю'),
                    ('topics','Темы'),('comments','Комментарии'),('votes','Голоса за темы'),('pending','Открытые Q&A без решения')]:
        v=total(last,k)
        old=total(items[-2],k) if len(items)>1 else None
        delta=f'{v-old:+d}' if v is not None and old is not None else '—'
        lines.append(f"| {label} | {v if v is not None else '—'} | {delta} |")
    if len(items)>1:
        lines += ['', 'Сравнение с '+items[-2]['at'][:16].replace('T',' ')+' UTC. Прочерк означает отсутствие замера.']
    lines+=['','### Проекты с наибольшим числом звёзд','']
    for name in leaders:
        lines.append(f"- [{name}](https://github.com/NGRsoftlab/{name}) · {repos[name]['stars']} ★")
    lines+=['','Откройте **Artifacts → ngr-analytics**, распакуйте архив и откройте **NGR_Analytics.html** в браузере.']
    return '\n'.join(lines)+'\n'


def export(items,output):
    output.mkdir(parents=True,exist_ok=True)
    data=json.dumps(items,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    (output/'history.json').write_text(data,encoding='utf-8')
    safe=data.replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    html=(HERE/'dashboard.html').read_text(encoding='utf-8').replace('/*HISTORY*/[]',safe)
    (output/'NGR_Analytics.html').write_text(html,encoding='utf-8')
    md=summary(items)
    (output/'Summary.md').write_text(md,encoding='utf-8')
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
            f.write(md)
    print(md)


if __name__=='__main__':
    cache=Path('previous/history.json')
    old=json.loads(cache.read_text(encoding='utf-8')) if cache.exists() else []
    seed=json.loads((HERE/'start.json').read_text(encoding='utf-8'))
    export(merge(seed,old,snapshot()),Path('report'))
