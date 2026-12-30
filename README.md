<p align="center"><a href="https://github.com/NGRsoftlab"><img src="profile/assets/banner.png" width="100%" alt="NGR Softlab Engineering — Security, Testing, Infrastructure"></a></p>

<p align="center">
  <strong><a href="https://github.com/NGRsoftlab">Project catalog</a></strong> ·
  <a href="https://github.com/orgs/NGRsoftlab/repositories">All repositories</a> ·
  <a href="https://www.ngrsoftlab.ru/">Website</a>
</p>

# NGR Softlab · GitHub profile

This repository powers the [NGR Softlab organization page](https://github.com/NGRsoftlab). It brings together our open-source tools, recent releases and engineering articles in English and Russian. For installation instructions or bug reports, follow the catalog link to the project you use.

<details>
<summary><strong>Русский · Как обновить профиль</strong></summary>

## Где вносить изменения

Этот README виден на странице репозитория `.github`. На [главной странице NGR Softlab](https://github.com/NGRsoftlab) GitHub показывает [profile/README.md](profile/README.md). Обе языковые версии раскрываются прямо на странице организации.

| Задача | Что изменить |
| --- | --- |
| Исправить русский текст | [profile/README.ru.md](profile/README.ru.md) за пределами блока `catalog`. Генератор перенесёт текст в основной файл. |
| Исправить английский текст | [profile/README.md](profile/README.md) внутри `inline-en`, за пределами блока `catalog`. |
| Добавить статью или обзор | [scripts/insights.json](scripts/insights.json). Порядок записей определяет, какие статьи видны сразу. |
| Уточнить категорию и переводы описания | [scripts/projects.json](scripts/projects.json). Новый публичный проект может попасть в каталог автоматически. |
| Изменить ссылки на примеры или исключить проект | Списки `GUIDES` и `SKIP` в [scripts/catalog.py](scripts/catalog.py). |
| Обновить оформление | [Руководство по стилю](branding/BRAND_GUIDE.md) и [графика профиля](profile/assets/). |

**Сохраняйте HTML-комментарии с границами секций.** Генератор перезаписывает блоки `catalog`, `inline-ru` и `stats`, а также SVG в [profile/assets/stats/](profile/assets/stats/). Даже если в README встречается комментарий о добавлении статей, новые ссылки вносите в JSON.

### Как добавить публикацию

1. Скопируйте объект в [списке публикаций](scripts/insights.json). Укажите уникальный HTTPS-адрес в `url`, заголовки в `en` и `ru`, автора или издание в `source_en` и `source_ru`.
2. В поле `group` укажите `team` для материалов команды или `media` для внешних обзоров и дискуссий. Первые три записи `team` видны сразу. Остальные статьи и материалы СМИ раскрываются отдельно.
3. После попадания правки в `main` проверьте [запуск в Actions](https://github.com/NGRsoftlab/.github/actions/workflows/catalog.yml) и откройте ссылку в обеих версиях профиля. Если добавили материал на другом языке, обновите пометку о языке в `insights_block`.

### Как проверить результат

[Update project catalog](https://github.com/NGRsoftlab/.github/actions/workflows/catalog.yml) запускается ежедневно по расписанию в 03:17 UTC, вручную через **Run workflow → main** и при изменениях в `main` по путям `scripts/**`, `tests/**`, `profile/README*.md` или [catalog.yml](.github/workflows/catalog.yml). Изменение только корневого README не запускает сборку.

Счётчики учитывают проекты из каталога, их основные языки, звёзды и все опубликованные релизы без черновиков и предварительных версий. В таблице показаны последние релизы максимум пяти разных проектов. Если данные не изменились, бот не создаст коммит.

Если в обеих версиях появилось одинаковое описание проекта, сравните его с полем About на GitHub. После изменения исходного описания обновите оба перевода и `about_hash` в [projects.json](scripts/projects.json). Команды для проверки и расчёта приведены ниже в **Local checks**.

</details>

## Maintainer guide

| To change | Edit |
| --- | --- |
| English copy | [profile/README.md](profile/README.md) inside `inline-en`, outside `catalog` |
| Russian copy | [profile/README.ru.md](profile/README.ru.md) outside `catalog`. The generator embeds it in the main profile. |
| Engineering Insights | [scripts/insights.json](scripts/insights.json) |
| Project categories and translations | [scripts/projects.json](scripts/projects.json) |
| Example links and exclusions | `GUIDES` and `SKIP` in [scripts/catalog.py](scripts/catalog.py) |
| Banner, icons and social preview | [Brand guide](branding/BRAND_GUIDE.md) and [profile assets](profile/assets/) |

Keep the section markers intact. The generator replaces the contents of `catalog`, `inline-ru` and `stats`, along with the [badge SVGs](profile/assets/stats/).

### Editorial updates

Copy an entry in [insights.json](scripts/insights.json). Give it a unique HTTPS `url`, titles in `en` and `ru`, and author or publisher names in `source_en` and `source_ru`. Set `group` to `team` for staff articles or `media` for external coverage.

The first three `team` entries appear in file order. Other articles and external coverage have separate expandable sections. Check the destination in both editions. If an article is in a language other than Russian, update the language note in `insights_block`.

### Catalog and releases

New public repositories are classified by name, topics and primary language. The generator skips forks, mirrors, archived and disabled repositories, as well as projects flagged as deprecated. Add any unmarked copies to `SKIP` in lowercase.

Badges count catalog projects, distinct primary languages, total stars and published releases across those projects. The release table shows the latest release from each of up to five projects, sorted by publication time. Both views exclude drafts and prereleases.

### Refresh the profile

[Update project catalog](https://github.com/NGRsoftlab/.github/actions/workflows/catalog.yml) is scheduled for 03:17 UTC daily. It also runs on pushes to `main` affecting `scripts/**`, `tests/**`, `profile/README*.md` or the [workflow file](.github/workflows/catalog.yml). For a manual refresh, choose **Run workflow → main**. Editing this root README alone does not trigger a refresh.

The workflow tests the generator before fetching public data. It commits only changed profile files in this repository. If publishing fails, check whether branch rules allow the workflow to push to `main`.

<details>
<summary><strong>Local checks · Локальная проверка</strong></summary>

Run the offline tests from the repository root with Python 3.10 or later. No third-party libraries are required.

```sh
python3 -B -m unittest discover -s tests -v
```

If a project's GitHub description changes, both editions show the new description until the translations and `about_hash` in [projects.json](scripts/projects.json) are updated. To calculate the new value, run the command and paste the current description at the prompt.

```sh
python3 -B -c 'from scripts.catalog import signature; print(signature(input("GitHub description: ")))'
```

The following commands fetch live GitHub data, rewrite generated files locally and show the changes. They do not publish anything.

```sh
python3 -B scripts/catalog.py
git diff -- profile/
git status --short -- profile/
```

</details>

[Organization profiles](https://docs.github.com/en/organizations/collaborating-with-groups-in-organizations/customizing-your-organizations-profile) · [Scheduled workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
