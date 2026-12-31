"""Render project pages from public catalog data and optional reviewed notes."""
import json
import re
from html import escape as h
from pathlib import Path
from urllib.parse import quote

from portal import seo

HERE = Path(__file__).parent
NOTES = json.loads((HERE / 'project_notes.json').read_text(encoding='utf-8'))
LEVELS = {
    'pre': ('Pre-alpha · по README', 'Pre-alpha · README'),
    'lab': ('Проверка на стенде', 'Lab evaluation'),
    'pilot': ('Кандидат для пилота', 'Pilot candidate'),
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
    stage = t(*LEVELS[record.get('level','unknown')])
    guide = p.get('guide')
    docs = repo+'#'+(quote(guide['anchor']) if guide else 'readme')
    readme = seo.link(docs, 'README ↗', 'button')
    if guide:
        readme = seo.link(docs, 'README · '+guide[lang]+' ↗', 'button')
    related = ''.join(seo.link(home+seo.suffix(k), seo.TOPICS[k][lang]['title']+' →','more')
                      for k in seo.groups(data) if name in seo.names_for(k))
    if related:
        related = '<h3>'+t('По теме','Related guide')+'</h3>'+related
    if note:
        steps = ''.join('<li>'+h(s)+'</li>' for s in note['steps'])
        scenario = f"""<h2>{h(note['scenario'])}</h2><ol>{steps}</ol>
<div class="outcome"><strong>{t('Ожидаемый результат','Expected result')}</strong><p>{h(note['result'])}</p></div>"""
        caution = note['limit']
    else:
        scenario = '<h2>'+t('Знакомство с проектом','Explore the project')+'</h2><p>'+t(
            'Откройте репозиторий и проверьте требования к окружению. Если в документации есть пример, повторите его на тестовых данных и сравните результат с описанием.',
            'Check the environment requirements in the repository. If the documentation includes an example, try it with test data and compare the result with the documentation.')+'</p>'
        caution = t('Для проекта пока нет отдельной оценки. Уточните совместимость, условия лицензии и поддержку у авторов.',
                    'This project has no individual assessment yet. Check compatibility, licensing and support with the maintainers.')
    summary = t('Рекомендация для первой проверки. Готовность к промышленной эксплуатации зависит от вашей среды.',
                'Suggested evaluation scope. Production suitability depends on your environment.')
    if not note or record.get('level')=='pre':
        summary = ''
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
<div class="columns"><section class="walk">
<div class="overline">{t('Быстрый старт','Quick start')}</div>
{scenario}
<h3>{t('Клонировать по HTTPS','Clone over HTTPS')}</h3>
<div class="clone"><code id="cmd">git clone {h(repo)}.git</code>
<button id="copy" hidden aria-live="polite">{t('Копировать','Copy')}</button></div>
{related}
</section>
<div class="sidebar"><section>
<h2>{t('Готовность к внедрению','Adoption readiness')}</h2>
<strong class="stage">{stage}</strong><p>{h(caution)}</p>
{('<p class="clarify">'+summary+'</p>') if summary else ''}
</section><section>
<h2>{t('На GitHub','On GitHub')}</h2><dl>{stats}</dl>
{seo.link(repo+'/releases',t('Релизы на GitHub ↗','GitHub releases ↗'),'more')}
</section></div></div></article>
<script>
const copyBtn=document.getElementById('copy'), cmd=document.getElementById('cmd');
copyBtn.hidden=false;
copyBtn.onclick=async()=>{{
 try{{await navigator.clipboard.writeText(cmd.textContent);copyBtn.textContent="{t('Скопировано','Copied')}"}}
 catch{{window.getSelection().selectAllChildren(cmd);copyBtn.textContent="{t('Выделено','Selected')}"}}
 setTimeout(()=>copyBtn.textContent="{t('Копировать','Copy')}",2200);
}};
</script>'''
    frame = seo.frame(home, back, change, other, '%%CONTENT%%')
    return frame.replace('%%LOGO%%',slots['LOGO']).replace('%%LICENSE%%',slots['LICENSE']).replace('%%CONTENT%%',content)
