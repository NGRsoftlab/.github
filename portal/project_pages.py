"""Render project pages from public catalog data and optional reviewed notes."""
import json
import re
from html import escape as h
from pathlib import Path
from urllib.parse import quote

from portal import seo

HERE = Path(__file__).parent
NOTES = json.loads((HERE / 'project_notes.json').read_text(encoding='utf-8'))
STARTS = json.loads((HERE / 'quickstarts.json').read_text(encoding='utf-8'))
LEVELS = {
    'production': ('Промышленная эксплуатация','Production use'),
    'runtime': ('Базовый образ для продакшена','Production base image'),
    'build': ('Сборка и поставка ПО','Build and delivery'),
    'testing': ('Тестирование систем перед выпуском','Pre-release testing'),
    'pre': ('Тестирование · pre-alpha','Testing · pre-alpha'),
    'existing': ('Существующие интеграции','Existing integrations'),
    'unknown': ('Требует оценки', 'Needs assessment'),
}
CATEGORIES = {
    'testing': ('Тестирование', 'Testing'), 'access': ('Доступ', 'Access'),
    'backend': ('Бэкенд', 'Backend'), 'data': ('Данные', 'Data'),
    'devops': ('DevOps', 'DevOps'), 'astra': ('Astra Linux', 'Astra Linux'),
}
# Reuse the catalog's own line icons.
icons = (HERE / 'template.html').read_text(encoding='utf-8').partition('const paths={')[2].partition('};')[0]
PATHS = dict(re.findall(r"'?([\w-]+)'?\s*:\s*'([a-zA-Z0-9., +\-]+)'", icons))


def schema(fields, project):
    return {'@context':'https://schema.org', '@type':'SoftwareSourceCode',
            'name':project['name'], 'description':fields['DESCRIPTION'],
            'url':fields['URL'], 'inLanguage':fields['LANG'],
            'image':fields['IMAGE'], 'codeRepository':seo.repository(project),
            'programmingLanguage':project['lang'],
            'publisher':{'@type':'Organization','name':'NGR Softlab','url':seo.GITHUB}}


def illustration(p):
    path = PATHS.get(p['name'], PATHS.get(p['group'], PATHS['backend']))
    return f'''<svg class="orbit" aria-hidden="true" viewBox="-185 -150 370 300" fill="none">
<defs>
 <pattern id="dots" width="17" height="17" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="currentColor" opacity=".27"/></pattern>
 <linearGradient id="glass" x2="1" y2="1"><stop stop-color="#b084ff"/><stop offset=".45" stop-color="#8236ed"/><stop offset="1" stop-color="#420693"/></linearGradient>
</defs>
<path d="M-183 -150h366v300h-366z" fill="url(#dots)"/>
<g stroke="currentColor">
<circle r="124" stroke-dasharray="2 7" opacity=".76"/><circle r="101" opacity=".35"/>
<ellipse rx="168" ry="64" transform="rotate(-27)" opacity=".72"/>
<ellipse rx="168" ry="64" transform="rotate(27)" opacity=".47"/>
<g fill="currentColor"><circle cx="150" cy="-76" r="4"/><circle cx="-90" cy="-46" r="3"/>
<circle cx="-150" cy="76" r="4"/><circle cx="90" cy="46" r="3"/></g>
<rect x="-65" y="-65" width="130" height="130" rx="35" transform="rotate(14)" fill="#8f52ff" fill-opacity=".26"/>
<rect x="-61" y="-61" width="122" height="122" rx="32" fill="url(#glass)" stroke="#d8baff"/>
</g>
<path d="{path}" transform="translate(-36 -36) scale(3)" stroke="white" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"/>
</svg>'''


def example_steps(steps, lang, offset=0):
    blocks = []
    hints = {'bash':'Bash', 'go':'Go · main.go', 'conf':'Logstash · lab.conf',
             'text':'Параметры' if lang == 'ru' else 'Settings'}
    copy = 'Копировать' if lang == 'ru' else 'Copy'
    for i, block in enumerate(steps, 1):
        title = h(block['title'][lang])
        hint = hints[block['syntax']]
        key = f"cmd-{offset+i}"
        blocks.append(f"""<div class="instruction">
<h3><span>{i}</span>{title}</h3>
<div class="sample"><div class="copybar"><span>{hint}</span>
<button class="copy-code" data-code="{key}" hidden aria-live="polite">{copy}</button></div>
<pre><code id="{key}">{h(block['code'])}</code></pre></div></div>""")
    return ''.join(blocks)


def origin(repo, revision, path, lang):
    url = repo+'/blob/'+revision+'/'+quote(path)
    label = h(path)+' · '+revision[:7]
    intro = 'По материалам' if lang=='ru' else 'Adapted from'
    return f'<div class="provenance">{intro} <a href="{url}">{label} ↗</a></div>'


def body(p, data, languages, lang, slots):
    def t(ru, en):
        return ru if lang == 'ru' else en

    home = languages[lang]['URL']
    other = t('en','ru')
    back = seo.link(home+'#projects', t('← Каталог проектов', '← Project catalog'), 'back')
    change = seo.link(languages[other]['URL']+seo.suffix(p), other.upper(), 'button')
    name, repo = p['name'], seo.repository(p)
    category = t(*CATEGORIES.get(p['group'], ('Проекты','Projects')))
    record = NOTES.get(name, {})
    note = record.get(lang)
    level = record.get('level','unknown')
    stage = t(*LEVELS[level])
    guide = p.get('guide')
    docs = repo+'#'+(quote(guide['anchor']) if guide else 'readme')
    readme = seo.link(docs, 'README ↗', 'button')
    if guide:
        readme = seo.link(docs, 'README · '+guide[lang]+' ↗', 'button')
    related = ''.join(seo.link(home+seo.suffix(k), seo.TOPICS[k][lang]['title']+' →','more')
                      for k in seo.groups(data) if name in seo.names_for(k))
    if related:
        related = '<h3>'+t('По теме','Related guide')+'</h3>'+related
    start = STARTS.get(name)
    caution = note['limit'] if note else t(
        'Уточните совместимость, условия лицензии и поддержку у авторов.',
        'Check compatibility, licensing and support with the maintainers.')
    scope = note['scope'] if note else t('Уровень готовности пока не оценён.', 'Readiness has not been assessed yet.')
    caveat = t('Что важно учесть','What to watch for')
    next_label = t('Что проверить у себя','Checks for your environment')
    if start:
        follow = start['next']
        attribution = origin(repo,start['revision'],start['source'],lang)
        follow_source = origin(repo,start['revision'],follow['source'],lang) if follow.get('source') else ''
        tutorial = f"""<div class="overline">{t('Быстрый старт','Quick start')}</div>
<h2>{h(start['title'][lang])}</h2><p class="needs"><b>{t('Перед запуском','Requirements')}</b> · {h(start['needs'][lang])}</p>
{attribution}
{example_steps(start['steps'],lang)}
<div class="outcome"><strong>{t('Как понять, что всё работает','How to verify')}</strong><p>{h(start['expect'][lang])}</p></div>
<details class="beyond"><summary>{t('Следующий шаг','Next exercise')} · {h(follow['title'][lang])}</summary>
{follow_source}
{example_steps(follow['steps'],lang,len(start['steps']))}
<div class="outcome"><strong>{t('Результат','Expected result')}</strong><p>{h(follow['expect'][lang])}</p></div></details>"""
        check = f'<h3>{next_label}</h3><p>{h(start["gate"][lang])}</p>'
    else:
        scenario = '<p>'+t('Сверьте требования и команды запуска в README проекта.',
                            'Check the project README for requirements and startup commands.')+'</p>'
        tutorial = f"""<h2>{t('Знакомство с проектом','Explore the project')}</h2>{scenario}<h3>{t('Исходный код','Source code')}</h3>
<div class="sample"><div class="copybar"><span>Bash</span>
<button class="copy-code" data-code="cmd-1" hidden aria-live="polite">{t('Копировать','Copy')}</button></div>
<pre><code id="cmd-1">git clone {h(repo)}.git</code></pre></div>"""
        check = ''
    alternative = ''
    if level == 'existing' and any(x['name']=='rexec' for x in data.get('projects',[])):
        alternative = seo.link(home+'projects/rexec/', t('Открыть rexec →','View rexec →'),'more')
    readiness = f"""<section class="readiness">
<h2>{t('Готовность к внедрению','Adoption readiness')}</h2>
<strong class="stage">{stage}</strong><p class="scope">{scope}</p>
<h3>{caveat}</h3><p>{h(caution)}</p>
{check}
{alternative}
</section>"""
    rows = [(t('Язык','Language'),p['lang']), (t('Звёзды','Stars'),p['stars']),
            (t('Форки','Forks'),p['forks']), (t('Последний push','Last push'),p.get('updated'))]
    if p.get('license') not in (None,'NOASSERTION','OTHER'):
        rows.append((t('Лицензия','License'),p['license']))
    stats = ''
    for key, value in rows:
        if value is None or value == '':
            continue
        text = h(str(value))
        if key in (t('Звёзды','Stars'),t('Форки','Forks'),t('Последний push','Last push')):
            text = f'<data value="{text}">{text}</data>'
        stats += f'<div><dt>{key}</dt><dd>{text}</dd></div>'
    content = f'''<article class="project">
<div class="p-hero"><div>
<div class="overline">{category} · {h(p['lang'])}</div>
<h1>{h(name)}</h1><p>{h(p[lang])}</p>
<div class="actions">{seo.link(repo,t('Репозиторий ↗','Repository ↗'),'button primary')}{readme}</div>
</div>{illustration(p)}</div>
<div class="columns"><section class="walk" id="quickstart">
{tutorial}
{related}
</section>
<div class="sidebar">{readiness}<section>
<h2>{t('На GitHub','On GitHub')}</h2><dl>{stats}</dl>
{seo.link(repo+'/releases',t('Релизы на GitHub ↗','GitHub releases ↗'),'more')}
</section></div></div></article>
<script>
for(const button of document.querySelectorAll('.copy-code')){{
 const cmd=document.getElementById(button.dataset.code);
 button.hidden=false;
 let timer;
 button.onclick=async()=>{{
  clearTimeout(timer);
  try{{
   await navigator.clipboard.writeText(cmd.textContent);
   button.textContent="{t('Скопировано','Copied')}";
  }}catch{{
   window.getSelection().selectAllChildren(cmd);
   button.textContent="{t('Выделено · Ctrl/Cmd+C','Selected · Ctrl/Cmd+C')}";
  }}
  timer=setTimeout(()=>button.textContent="{t('Копировать','Copy')}",2700);
 }};
}}
</script>'''
    frame = seo.frame(home, back, change, other, '%%CONTENT%%')
    return frame.replace('%%LOGO%%',slots['LOGO']).replace('%%LICENSE%%',slots['LICENSE']).replace('%%CONTENT%%',content)
