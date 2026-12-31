"""Static markup shared by the interactive portal and its bilingual topic pages."""
import json
import re
from html import escape as h
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

TOPICS = json.loads(Path(__file__).with_name('topics.json').read_text(encoding='utf-8'))
GITHUB = 'https://github.com/NGRsoftlab'
BOARD = 'https://github.com/orgs/NGRsoftlab/discussions'
LEAD = {'ru': 'Открытые инструменты для информационной безопасности, тестирования и инфраструктуры.',
        'en': 'Open source tools for cybersecurity, software testing and infrastructure.'}


def category(group):
    return TOPICS[group].get('category', group)


def names_for(group):
    return {name for row in TOPICS[group]['tools'] for name in row}


def groups(data):
    # Publish reviewed comparisons only while all referenced projects remain eligible.
    live = {(p['group'],p['name']) for p in data.get('projects', [])}
    return [k for k in TOPICS if all((category(k),n) in live for n in names_for(k))]


def project_slug(name):
    if name in ('.','..') or not re.fullmatch(r'[A-Za-z0-9._-]+', name):
        raise ValueError('Unsafe project path')
    # GitHub names cannot contain ~. Keep hidden directories out of Pages artifacts.
    return ('' if name[0].isalnum() else 'p~') + name.lower()


def suffix(group):
    if isinstance(group, dict):
        return 'projects/' + project_slug(group['name']) + '/'
    return 'topics/' + TOPICS[group]['slug'] + '/' if group else ''


def pages(data, languages):
    for lang in languages:
        for group in [None, *groups(data), *data.get('projects', [])]:
            yield lang, group, languages[lang]['URL'] + suffix(group)


def sitemap(data, languages):
    root = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for _, _, address in pages(data, languages):
        ET.SubElement(ET.SubElement(root, 'url'), 'loc').text = address
    ET.indent(root)
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def alternates(languages, group):
    urls = {key: entry['URL'] + suffix(group) for key, entry in languages.items()}
    urls['x-default'] = urls['ru']
    return '\n'.join(f'<link rel="alternate" hreflang="{lang}" href="{h(url)}">' for lang, url in urls.items())


def repository(p):
    return GITHUB + '/' + p['name']


def structured(fields, projects):
    entries = [
        {'@type': 'ListItem', 'position': n, 'url': fields['URL'] + suffix(p),
         'name': p['name'], 'description': p[fields['LANG']]}
        for n, p in enumerate(projects, 1)
    ]
    doc = {'@context': 'https://schema.org', '@type': 'CollectionPage',
           'name': fields['TITLE'], 'description': fields['DESCRIPTION'],
           'url': fields['URL'], 'inLanguage': fields['LANG'],
           'publisher': {'@type': 'Organization', 'name': 'NGR Softlab',
                         'url': 'https://www.ngrsoftlab.ru/', 'sameAs': [GITHUB]},
           'mainEntity': {'@type': 'ItemList', 'numberOfItems': len(entries),
                          'itemListElement': entries}}
    text = json.dumps(doc, ensure_ascii=False, separators=(',', ':'))
    return text.replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026')


def link(url, label, cls=''):
    return f'<a class="{cls}" href="{h(url)}">{h(label)}</a>'


def cards(projects, lang, home):
    result = []
    for p in projects:
        url = repository(p)
        guide = p.get('guide')
        anchor = link(url+'#'+quote(guide['anchor']), guide[lang]+' ↗', 'guide') if guide else ''
        result.append(f'<article class="card static"><h3>{link(home+suffix(p),p["name"])}</h3>'
                      f'<p>{h(p[lang])}</p><div class="bottom"><span>{h(p["lang"])}</span>'
                      f'{anchor}{link(url,"GitHub ↗","guide")}</div></article>')
    return ''.join(result)


def tools_label(group):
    names = sorted(names_for(group))
    return TOPICS[group].get('hint') or ' · '.join(names)


def guide_menu(data, languages, lang):
    labels = {'ru': 'Руководства', 'en': 'Guides'}
    links = []
    for group in groups(data):
        ru, en = (languages[key]['URL'] + suffix(group) for key in ('ru','en'))
        href = languages[lang]['URL'] + suffix(group)
        hint = tools_label(group)
        links.append(f'<a href="{href}" data-key="{category(group)}" data-tools="{h(" ".join(sorted(names_for(group))))}" data-ru="{ru}" data-en="{en}">'
                     f'<small>{h(hint)}</small><span lang="ru">{h(TOPICS[group]["ru"]["title"])}</span>'
                     f'<span lang="en">{h(TOPICS[group]["en"]["title"])}</span></a>')
    if not links:
        return ''
    return ('<div class="guide-bar"><details id="manuals"><summary>'
            f'<span lang="ru">{labels["ru"]}</span><span lang="en">{labels["en"]}</span>'
            '</summary><div class="guide-menu">'+''.join(links)+'</div></details>'
            '<a id="direct" hidden></a></div>')


def article(fields, projects):
    return {'@context': 'https://schema.org', '@type': 'TechArticle',
            'headline': fields['SOCIAL_TITLE'], 'description': fields['DESCRIPTION'],
            'url': fields['URL'], 'inLanguage': fields['LANG'], 'image': fields['IMAGE'],
            'publisher': {'@type': 'Organization', 'name': 'NGR Softlab',
                          'url': 'https://www.ngrsoftlab.ru/'},
            'about': [{'@type': 'SoftwareSourceCode', 'name': p['name'],
                       'codeRepository': repository(p)} for p in projects]}


def comparison(group, lang, projects, home):
    ru = lang == 'ru'
    labels = ['Ваша задача','Проект','На что обратить внимание'] if ru else ['Task','Project','What to check']
    quick = 'Быстрый старт →' if ru else 'Quick start →'
    heads = ''.join(f'<th scope="col">{label}</th>' for label in labels)
    rows = []
    for names, (task, detail) in zip(TOPICS[group]['tools'], TOPICS[group][lang]['rows'], strict=True):
        tools = ''.join('<div>'+link(home+suffix(projects[name]), name+' →')
                        +link(home+suffix(projects[name])+'#quickstart',quick,'source-link')
                        +link(repository(projects[name]), 'GitHub ↗','source-link')+'</div>' for name in names)
        rows.append(f'<tr><th scope="row">{h(task)}</th><td>{tools}</td><td>{h(detail)}</td></tr>')
    return f'<table><thead><tr>{heads}</tr></thead><tbody>{"".join(rows)}</tbody></table>'


def static_content(data, lang, languages):
    ru = lang == 'ru'
    labels = (['Проекты','Релизы','Публикации','Обсуждения'] if ru
              else ['Projects','Releases','Articles','Discussions'])
    other = 'en' if ru else 'ru'
    projects = data.get('projects', [])
    releases = ''.join(link(r['url'], f'{r["name"]} · {r["tag"]} · {r["date"]}', 'line')
                       for r in data.get('releases', []))
    discussions = ''.join(link(BOARD+'/'+d['number'], d[lang], 'line') for d in data.get('talks', []))
    articles = ''.join('<article class="card"><h3 class="readtitle">'+link(a['url'], a[lang])
                       +'</h3><div class="by">'+h(a['source_'+lang])+'</div></article>'
                       for a in data.get('articles', []))
    return {'INITIAL_NAV': ''.join(link('#'+k, v) for k,v in zip(['projects','releases','articles','discussions'],labels)),
            'OTHER_LANG': link(languages[other]['URL'], other.upper(), 'static-lang'),
            'LEAD': LEAD[lang], 'CAT': 'Каталог проектов' if ru else 'Project catalog',
            'ITEMS': cards(projects, lang, languages[lang]['URL']), 'COUNT': str(len(projects)),
            'GUIDE_MENU': guide_menu(data, languages, lang),
            'RELTITLE': 'Последние релизы' if ru else 'Latest releases', 'RELEASES': releases,
            'DISTITLE': 'Обсуждения на GitHub' if ru else 'GitHub Discussions',
            'TALKS': discussions + link(BOARD, 'Все обсуждения' if ru else 'All discussions', 'line'),
            'READTITLE': 'Инженерные публикации' if ru else 'Engineering insights', 'ARTICLES': articles}


def practice(group, lang):
    topic = TOPICS[group]
    article = topic[lang]
    check = article['check']
    ru = lang == 'ru'
    label = 'Задача для самопроверки' if ru else 'Check your reasoning'
    options = [('correct', 'Верно' if ru else 'Correct', article['example']),
               ('alternative', 'Стоит перепроверить' if ru else 'Take another look', check['reason'])]
    if not topic['correct_first']:
        options.reverse()
    choices = ''.join(
        f'<details name="answer"><summary><b aria-hidden="true">{i}</b>{h(check[key])}</summary>'
        f'<p><strong>{verdict}.</strong> {h(reason)}</p></details>'
        for i, (key, verdict, reason) in zip('AB', options))
    return f"""<aside><div class="exercise">
<div class="task"><div class="overline">{label}</div><pre dir="ltr"><code>{h(topic['sample'])}</code></pre></div>
<div class="options"><h2>{h(check['question'])}</h2>{choices}</div>
</div></aside>"""


def topic_body(group, data, projects, languages, lang):
    ru = lang == 'ru'
    other = 'en' if ru else 'ru'
    home = languages[lang]['URL']
    article = TOPICS[group][lang]
    change = link(languages[other]['URL']+suffix(group), other.upper(), 'button')
    back = link(home+'#projects', '← Каталог проектов' if ru else '← Project catalog', 'back')
    start = 'Как выбрать инструмент' if ru else 'Choosing a tool'
    if group == 'ldap':
        start = 'Что проверить в настройках' if ru else 'Configuration checks'
    elif len(names_for(group)) == 1:
        start = 'Подготовка к проверке' if ru else 'Test setup'
    jump = 'Перейти к задаче ↓' if ru else 'Try the exercise ↓'
    caution = 'Что важно учесть' if ru else 'Keep in mind'
    label = 'Практическое руководство' if ru else 'Practical guide'
    active = {p['name']:p for p in projects}
    steps = ''.join(f'<li>{h(line)}</li>' for line in article['steps'])
    content = f'''<article class="manual">

<div class="topic-intro">
<div class="overline">{label}</div>
<h1>{h(article['title'])}</h1><p>{h(article['intro'])}</p>
<a class="jump" href="#practice">{jump}</a>
</div>
<section><h2>{start}</h2>{comparison(group,lang,active,home)}</section>
<section class="experiment"><h2>{h(article['case'])}</h2><ol>{steps}</ol></section>
<div id="practice">{practice(group,lang)}</div>
<section class="caution"><h2>{caution}</h2><p>{h(article['limit'])}</p></section>
</article>
'''
    return frame(home, back, change, other, content)


def frame(home, back, change, other, content):
    return f'''<body class="topic">
<header><div class="wrap row between">
<a class="brand" href="{home}"><img alt="NGR Softlab" src="data:image/png;base64,%%LOGO%%"></a>
<div class="tools">{change}<button id="mode" hidden></button><a class="button" href="{GITHUB}">GitHub</a></div>
</div></header>
<main class="wrap">
<p>{back}</p>
{content}
</main>
<footer><div class="wrap row between">{back}{link(home,'NGR Softlab Engineering')}</div></footer>
<template id="manrope-license">%%LICENSE%%</template>
<script>
const mode = document.getElementById('mode'), root = document.documentElement;
function theme(light){{
 root.dataset.theme = light?'light':'dark';
 mode.textContent = light?'☾':'☀';
 mode.setAttribute('aria-label', root.lang==='ru' ? (light?'Тёмная тема':'Светлая тема') : (light?'Dark mode':'Light mode'));
}}
let light = false;
try{{light=localStorage.getItem('ngr.eng.theme')==='light'}}catch{{}}
theme(light);
mode.hidden=false;
mode.onclick=()=>{{
 theme(root.dataset.theme!=='light');
 try{{localStorage.setItem('ngr.eng.theme',root.dataset.theme)}}catch{{}}
}};
document.querySelector('.tools a').onclick=()=>{{
 try{{localStorage.setItem('ngr.eng.language','{other}')}}catch{{}}
}};
</script>
</body></html>'''
