<p align="center"><img src="https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/winter/tree/banner.png" width="100%" alt="NGR Softlab Engineering — безопасность, тестирование и инфраструктура"></p>

<p align="center"><a href="https://github.com/NGRsoftlab">English</a> · <strong>Русский</strong>　 |　 <a href="https://www.ngrsoftlab.ru/">Сайт</a> · <a href="https://github.com/orgs/NGRsoftlab/repositories">Все репозитории</a></p>

<!-- seasonal:start -->
> ✨ С Новым годом! Пусть сборки будут зелёными, системы — отказоустойчивыми, а праздники — без инцидентов.
<!-- seasonal:end -->

В **NGR Softlab** мы создаём продукты для информационной безопасности. Здесь собраны наши инструменты для тестирования систем защиты, интеграции со службами каталогов и автоматизации инфраструктуры.

## Каталог разработок

**[Найти проект по задаче или языку →](https://ngrsoftlab.github.io/.github/?lang=ru#projects)**

<!-- catalog:start -->

| Тестирование | Примеры на Go |
|---|---|
| [Выбрать сценарий проверки SIEM](https://github.com/NGRsoftlab/Eventra#что-можно-проверить) · Eventra | [Подключиться к Active Directory](https://github.com/NGRsoftlab/ldapper#quick-start) · ldapper |
| [Создать шесть файлов за минуту](https://github.com/NGRsoftlab/FileStorm#первая-задача) · FileStorm | [Отправить персонализированные письма](https://github.com/NGRsoftlab/mailer#bulk-send) · mailer |
| [Развернуть Allure Hub в Docker](https://github.com/NGRsoftlab/Allure-Hub#быстрый-старт) · Allure-Hub | [Передать и проверить файл по SSH](https://github.com/NGRsoftlab/rexec#quick-start) · rexec |

**Что хотите сделать?** · 28 проектов

<details>
<summary><img src="https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/icons/testing.svg" width="20" height="20" alt=""> &nbsp;<strong>Проверить систему защиты или сравнить прогоны тестов</strong> · 4</summary>

| Проект | Задача | В README |
|---|---|---|
| [Eventra](https://github.com/NGRsoftlab/Eventra) · Go | Проверить SIEM или NDR на тестовых событиях и трафике через веб-интерфейс. | [Быстрый старт](https://github.com/NGRsoftlab/Eventra#быстрый-старт) |
| [FileStorm](https://github.com/NGRsoftlab/FileStorm) · Go | Проверить обработку потока файлов разных размеров и форматов. | [Выбор нагрузки](https://github.com/NGRsoftlab/FileStorm#выбор-нагрузки) |
| [Allure-Hub](https://github.com/NGRsoftlab/Allure-Hub) · Python | Хранить историю отчётов Allure и сравнивать прогоны разных веток. | [GitLab CI](https://github.com/NGRsoftlab/Allure-Hub#подключение-gitlab-ci) |
| [pulsar](https://github.com/NGRsoftlab/pulsar) · Go | Генерировать Syslog или NetFlow v5 из командной строки. Стадия pre-alpha. | [Пример запуска](https://github.com/NGRsoftlab/pulsar#usage) |

</details>

<details>
<summary><img src="https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/icons/access.svg" width="20" height="20" alt=""> &nbsp;<strong>Подключиться к LDAP или работать по SSH</strong> · 3</summary>

| Проект | Задача | В README |
|---|---|---|
| [ldapper](https://github.com/NGRsoftlab/ldapper) · Go | Работать с Active Directory, OpenLDAP и FreeIPA через единый API на Go. | [Адаптеры LDAP](https://github.com/NGRsoftlab/ldapper#shipped-adapters) |
| [rexec](https://github.com/NGRsoftlab/rexec) · Go | Выполнять команды локально и по SSH, передавать файлы по SCP или SFTP. | [Передача файлов](https://github.com/NGRsoftlab/rexec#file-transfers) |
| [ssh-executor](https://github.com/NGRsoftlab/ssh-executor) · Go | Получить вывод удалённой команды или отправить файл по SCP через ssh-executor. | [Примеры SSH](https://github.com/NGRsoftlab/ssh-executor#examples) |

</details>

<details>
<summary><img src="https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/icons/backend.svg" width="20" height="20" alt=""> &nbsp;<strong>Добавить в сервис почту, кеш или логирование</strong> · 5</summary>

| Проект | Задача | В README |
|---|---|---|
| [mailer](https://github.com/NGRsoftlab/mailer) · Go | Отправлять письма параллельно через пул SMTP-соединений. | [Вложения](https://github.com/NGRsoftlab/mailer#attachments) |
| [ngr-nested](https://github.com/NGRsoftlab/ngr-nested) · Go | Читать и изменять данные во вложенных структурах Go. | [Чтение JSON](https://github.com/NGRsoftlab/ngr-nested#func-fromjsonstring) |
| [ngr-dbpool](https://github.com/NGRsoftlab/ngr-dbpool) · Go | Повторно использовать подключения к БД через sqlx. | [Пример с sqlx](https://github.com/NGRsoftlab/ngr-dbpool#example) |
| [ngr-cacher](https://github.com/NGRsoftlab/ngr-cacher) · Go | Кешировать данные в памяти и задавать срок их хранения. | [Обновление кеша](https://github.com/NGRsoftlab/ngr-cacher#with-refresh-example) |
| [ngr-logging](https://github.com/NGRsoftlab/ngr-logging) · Go | Унифицировать запись логов в Go-сервисах. | [Примеры](https://github.com/NGRsoftlab/ngr-logging#examples) |

</details>

<details>
<summary><img src="https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/icons/data.svg" width="20" height="20" alt=""> &nbsp;<strong>Передавать и обогащать события в Syslog, NATS и Logstash</strong> · 3</summary>

| Проект | Задача | В README |
|---|---|---|
| [ngr-sysloger](https://github.com/NGRsoftlab/ngr-sysloger) · Go | Отправлять события Syslog из Go-сервиса с поддержкой формата CEF. | [Пример CEF](https://github.com/NGRsoftlab/ngr-sysloger#example-see-_test-files) |
| [ngr-nats-client](https://github.com/NGRsoftlab/ngr-nats-client) · Go | Публиковать сообщения и управлять потоками и потребителями NATS JetStream. | [Группы потребителей](https://github.com/NGRsoftlab/ngr-nats-client#consumer-group) |
| [ngr-logstash-filter-jetstream](https://github.com/NGRsoftlab/ngr-logstash-filter-jetstream) · Ruby | Обогащать события Logstash данными из JetStream KV. | [Чтение из KV](https://github.com/NGRsoftlab/ngr-logstash-filter-jetstream#basic-get-operations) |

</details>

<details>
<summary><img src="https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/icons/devops.svg" width="20" height="20" alt=""> &nbsp;<strong>Собрать образ или загрузить артефакты в Nexus</strong> · 2</summary>

| Проект | Задача | В README |
|---|---|---|
| [Image-builder](https://github.com/NGRsoftlab/Image-builder) · Shell | Собрать минимальный базовый образ Astra Linux с нуля. | [Инструкция](https://github.com/NGRsoftlab/Image-builder#how-to-work-with) |
| [Nexus-publisher-toolkit](https://github.com/NGRsoftlab/Nexus-publisher-toolkit) · Shell | Управлять репозиториями и импортировать артефакты в Sonatype Nexus. | [Создание репозитория](https://github.com/NGRsoftlab/Nexus-publisher-toolkit#create-repositories) |

</details>

<details>
<summary><img src="https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/icons/astra.svg" width="20" height="20" alt=""> &nbsp;<strong>Выбрать контейнер на Astra Linux</strong> · 11</summary>

**Базовые образы для приложений**

| Проект | Задача | В README |
|---|---|---|
| [Astra-golang-image](https://github.com/NGRsoftlab/Astra-golang-image) · Shell | Использовать базовый образ Go. | [Использование](https://github.com/NGRsoftlab/Astra-golang-image#how-to-use-this-image) |
| [Astra-python-image](https://github.com/NGRsoftlab/Astra-python-image) · Shell | Использовать базовый образ Python. | [Python и pip](https://github.com/NGRsoftlab/Astra-python-image#extra-pip-and-python-args) |
| [Astra-nodejs-image](https://github.com/NGRsoftlab/Astra-nodejs-image) · Shell | Использовать базовый образ Node.js. | [Использование](https://github.com/NGRsoftlab/Astra-nodejs-image#how-to-use-this-image) |
| [Astra-axiomjdk-image](https://github.com/NGRsoftlab/Astra-axiomjdk-image) · Shell | Выбрать среду Java с Axiom JDK. | [Варианты образа](https://github.com/NGRsoftlab/Astra-axiomjdk-image#image-variants) |

**Среды сборки**

| Проект | Задача | В README |
|---|---|---|
| [Astra-golang-build-utils-image](https://github.com/NGRsoftlab/Astra-golang-build-utils-image) · Shell | Подготовить среду сборки для Go. | [Требования](https://github.com/NGRsoftlab/Astra-golang-build-utils-image#assembly-requirements) |
| [Astra-python-build-utils-image](https://github.com/NGRsoftlab/Astra-python-build-utils-image) · Makefile | Подготовить среду сборки для Python. | [Переменные сборки](https://github.com/NGRsoftlab/Astra-python-build-utils-image#assembly-variables) |
| [Astra-nodejs-build-utils-image](https://github.com/NGRsoftlab/Astra-nodejs-build-utils-image) · Makefile | Подготовить среду сборки для Node.js. | [Требования](https://github.com/NGRsoftlab/Astra-nodejs-build-utils-image#assembly-requirements) |

**Серверы, базы данных и Docker**

| Проект | Задача | В README |
|---|---|---|
| [Astra-NGINX-scratch](https://github.com/NGRsoftlab/Astra-NGINX-scratch) · Shell | Запустить NGINX в минимальном образе на базе scratch. | [Запуск NGINX](https://github.com/NGRsoftlab/Astra-NGINX-scratch#how-to-use-this-image) |
| [Astra-apache-httpd](https://github.com/NGRsoftlab/Astra-apache-httpd) · Shell | Настроить Apache HTTP Server. | [Настройка](https://github.com/NGRsoftlab/Astra-apache-httpd#configuration) |
| [Astra-postgrespro-image](https://github.com/NGRsoftlab/Astra-postgrespro-image) · Shell | Развернуть Postgres Pro в контейнере. | [Запуск СУБД](https://github.com/NGRsoftlab/Astra-postgrespro-image#how-to-run-this) |
| [Astra-docker-image](https://github.com/NGRsoftlab/Astra-docker-image) · Shell | Использовать Docker CLI или Docker-in-Docker в CI. | [Пример для CI](https://github.com/NGRsoftlab/Astra-docker-image#how-to-use-in-ci) |

</details>

## Последние релизы

| Проект | Версия | Дата публикации (UTC) |
|---|---|---|
| [Eventra](https://github.com/NGRsoftlab/Eventra) | [v1.1.4](https://github.com/NGRsoftlab/Eventra/releases/tag/v1.1.4) | 18.12.2026 |
| [mailer](https://github.com/NGRsoftlab/mailer) | [v1.0.0](https://github.com/NGRsoftlab/mailer/releases/tag/v1.0.0) | 24.11.2026 |
| [ldapper](https://github.com/NGRsoftlab/ldapper) | [v1.0.8](https://github.com/NGRsoftlab/ldapper/releases/tag/v1.0.8) | 23.11.2026 |
| [ngr-nats-client](https://github.com/NGRsoftlab/ngr-nats-client) | [v1.0.0](https://github.com/NGRsoftlab/ngr-nats-client/releases/tag/v1.0.0) | 28.07.2026 |
| [ngr-sysloger](https://github.com/NGRsoftlab/ngr-sysloger) | [v1.1.3](https://github.com/NGRsoftlab/ngr-sysloger/releases/tag/v1.1.3) | 04.02.2026 |

## Инженерные публикации

- [ClickHouse или OpenSearch для SIEM&#63; Запись событий и корреляция](https://www.ngrsoftlab.ru/tpost/od42b24sy1-mifi-i-legendi-siem-na-clickhouse) — Илья Одинцов
- [Прокси, киоск или изолированный браузер&#63; Веб-сессии в Infrascope](https://www.ngrsoftlab.ru/tpost/yuttt1vla1-modul-izolirovannih-prilozhenii-bezopasn) — Алексей Дашков
- [От правила корреляции к сценарию реагирования в Git с Alertix 3.9](https://www.ngrsoftlab.ru/tpost/yvfy5k4g81-siem-vmesto-irp-kak-rabotaet-avtomatizir) — Илья Одинцов

<details>
<summary>Другие материалы NGR Softlab</summary>

- [Как выдавать секреты приложениям в распределённой инфраструктуре](https://www.ngrsoftlab.ru/tpost/olrfzyad71-masshtabirovanie-pam-effektivnoe-upravle) — Дмитрий Симак
- [Как компании используют NTA и NDR в 2026 году](https://www.ngrsoftlab.ru/page395263009.html) — Результаты исследования &#183; Полный отчёт по почте

</details>

<details>
<summary>Дискуссии и обзоры в СМИ</summary>

- [Как оценить ресурсы и масштабировать SIEM. Обсуждение с экспертами NGR Softlab](https://cisoclub.ru/praktika-primenenija-siem/) — CISOCLUB &#183; 2024
- [Обзор Infrascope 25.1 — сессии, пароли и доступ к базам данных](https://www.anti-malware.ru/reviews/Infrascope-25-1) — Anti-Malware.ru &#183; 2025
- [Обзор Dataplan 1.10 — поведенческая аналитика и анализ ролей](https://www.anti-malware.ru/reviews/Dataplan-1-10) — Anti-Malware.ru &#183; 2024

</details>

<!-- catalog:end -->

<!-- discussions:start -->
## Обсуждения на GitHub

- [FileStorm: генератор создал шесть файлов. Почему папка пуста&#63;](https://github.com/orgs/NGRsoftlab/discussions/2) · 30.12.2026

[Все обсуждения](https://github.com/orgs/NGRsoftlab/discussions) · [Вопросы и ответы](https://github.com/orgs/NGRsoftlab/discussions/categories/q-a)
<!-- discussions:end -->

<!-- activity:start -->
## Активность разработки

янв 2026 – дек 2026 · **213** коммитов · Активные проекты — **22 из 28**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/activity/activity-ru-dark.svg?v=b2aa4f49abd2">
  <img width="100%" src="https://raw.githubusercontent.com/NGRsoftlab/.github/main/profile/assets/activity/activity-ru-light.svg?v=9f9968239e6e" alt="Число активных проектов по месяцам. Данные приведены в таблице ниже.">
</picture>

<details>
<summary>Данные по месяцам и методика подсчёта</summary>

Проект активен в месяце, если в его основной ветке есть хотя бы один коммит за этот месяц. Учитываем текущий состав публичного каталога и дату коммита по UTC. Коммиты слияния исключаем. Текущий месяц ещё идёт.

| Месяц | Активные проекты | Коммиты |
| --- | ---: | ---: |
| янв 2026 | 7 | 14 |
| фев 2026 | 9 | 10 |
| мар 2026 | 2 | 8 |
| апр 2026 | 2 | 5 |
| май 2026 | 4 | 6 |
| июн 2026 | 2 | 2 |
| июл 2026 | 3 | 8 |
| авг 2026 | 4 | 9 |
| сен 2026 | 3 | 8 |
| окт 2026 | 2 | 12 |
| ноя 2026 | 3 | 112 |
| дек 2026 | 3 | 19 |

</details>
<!-- activity:end -->

<!-- careers:start -->
## Карьера в NGR Softlab

Познакомьтесь с задачами наших инженеров на примере открытых проектов.

- Как проверить SIEM на тестовых событиях? → [Eventra](https://github.com/NGRsoftlab/Eventra#что-можно-проверить)
- Как работать с Active Directory, OpenLDAP и FreeIPA через единый API на Go? → [ldapper](https://github.com/NGRsoftlab/ldapper#shipped-adapters)
- Как сохранять отчёты Allure из GitLab CI и сравнивать прогоны разных веток? → [Allure-Hub](https://github.com/NGRsoftlab/Allure-Hub#подключение-gitlab-ci)

**[Вакансии на hh.ru](https://hh.ru/employer/5403296)** · [О компании](https://www.ngrsoftlab.ru/about)
<!-- careers:end -->

## Как поучаствовать

<!-- feedback:start -->
**[Куда сообщить об ошибке, предложить правку или обратиться за помощью](https://github.com/NGRsoftlab/.github/blob/main/profile/community/README.ru.md)**

Три ссылки ниже открывают черновики публичных заявок в [NGRsoftlab/.github](https://github.com/NGRsoftlab/.github/issues).

- [Сообщить о битой ссылке или ошибке в каталоге](https://github.com/NGRsoftlab/.github/issues/new?title=%D0%9F%D1%80%D0%B0%D0%B2%D0%BA%D0%B0%20%D0%BF%D1%80%D0%BE%D1%84%D0%B8%D0%BB%D1%8F&body=%3C%21--%20%D0%97%D0%B0%D1%8F%D0%B2%D0%BA%D0%B0%20%D0%B1%D1%83%D0%B4%D0%B5%D1%82%20%D0%BF%D1%83%D0%B1%D0%BB%D0%B8%D1%87%D0%BD%D0%BE%D0%B9.%20%D0%9D%D0%B5%20%D1%83%D0%BA%D0%B0%D0%B7%D1%8B%D0%B2%D0%B0%D0%B9%D1%82%D0%B5%20%D1%81%D0%B5%D0%BA%D1%80%D0%B5%D1%82%D1%8B%2C%20%D0%B4%D0%B0%D0%BD%D0%BD%D1%8B%D0%B5%20%D0%B7%D0%B0%D0%BA%D0%B0%D0%B7%D1%87%D0%B8%D0%BA%D0%BE%D0%B2%20%D0%B8%20%D0%B4%D0%B5%D1%82%D0%B0%D0%BB%D0%B8%20%D1%83%D1%8F%D0%B7%D0%B2%D0%B8%D0%BC%D0%BE%D1%81%D1%82%D0%B5%D0%B9.%20--%3E%0A%0A%2A%2A%D0%A1%D1%81%D1%8B%D0%BB%D0%BA%D0%B0%20%D0%BD%D0%B0%20%D1%81%D1%82%D1%80%D0%B0%D0%BD%D0%B8%D1%86%D1%83%20%D0%B8%D0%BB%D0%B8%20%D0%BF%D1%80%D0%BE%D0%B5%D0%BA%D1%82%2A%2A%0A%0A%0A%2A%2A%D0%A0%D0%B0%D0%B7%D0%B4%D0%B5%D0%BB%20%D0%B8%20%D1%8F%D0%B7%D1%8B%D0%BA%2A%2A%0A%0A%0A%2A%2A%D0%A7%D1%82%D0%BE%20%D0%BD%D0%B5%20%D1%82%D0%B0%D0%BA%3F%2A%2A%0A%0A%0A%2A%2A%D0%9A%D0%B0%D0%BA%20%D0%B8%D1%81%D0%BF%D1%80%D0%B0%D0%B2%D0%B8%D1%82%D1%8C%20%D0%B8%D0%BB%D0%B8%20%D0%BA%D1%83%D0%B4%D0%B0%20%D0%B4%D0%BE%D0%BB%D0%B6%D0%BD%D0%B0%20%D0%B2%D0%B5%D1%81%D1%82%D0%B8%20%D1%81%D1%81%D1%8B%D0%BB%D0%BA%D0%B0%3F%2A%2A%0A%0A)
- [Предложить статью](https://github.com/NGRsoftlab/.github/issues/new?title=%D0%A1%D1%82%D0%B0%D1%82%D1%8C%D1%8F%20%D0%B4%D0%BB%D1%8F%20%D0%BF%D1%80%D0%BE%D1%84%D0%B8%D0%BB%D1%8F&body=%3C%21--%20%D0%97%D0%B0%D1%8F%D0%B2%D0%BA%D0%B0%20%D0%B1%D1%83%D0%B4%D0%B5%D1%82%20%D0%BF%D1%83%D0%B1%D0%BB%D0%B8%D1%87%D0%BD%D0%BE%D0%B9.%20%D0%9D%D0%B5%20%D1%83%D0%BA%D0%B0%D0%B7%D1%8B%D0%B2%D0%B0%D0%B9%D1%82%D0%B5%20%D1%81%D0%B5%D0%BA%D1%80%D0%B5%D1%82%D1%8B%2C%20%D0%B4%D0%B0%D0%BD%D0%BD%D1%8B%D0%B5%20%D0%B7%D0%B0%D0%BA%D0%B0%D0%B7%D1%87%D0%B8%D0%BA%D0%BE%D0%B2%20%D0%B8%20%D0%B4%D0%B5%D1%82%D0%B0%D0%BB%D0%B8%20%D1%83%D1%8F%D0%B7%D0%B2%D0%B8%D0%BC%D0%BE%D1%81%D1%82%D0%B5%D0%B9.%20--%3E%0A%0A%2A%2A%D0%9D%D0%B0%D0%B7%D0%B2%D0%B0%D0%BD%D0%B8%D0%B5%20%D0%B8%20%D0%BF%D1%83%D0%B1%D0%BB%D0%B8%D1%87%D0%BD%D0%B0%D1%8F%20%D1%81%D1%81%D1%8B%D0%BB%D0%BA%D0%B0%2A%2A%0A%0A%0A%2A%2A%D0%90%D0%B2%D1%82%D0%BE%D1%80%20%D0%B8%D0%BB%D0%B8%20%D0%B8%D0%B7%D0%B4%D0%B0%D0%BD%D0%B8%D0%B5%20%D0%B8%20%D1%8F%D0%B7%D1%8B%D0%BA%20%D0%BC%D0%B0%D1%82%D0%B5%D1%80%D0%B8%D0%B0%D0%BB%D0%B0%2A%2A%0A%0A%0A%2A%2A%D0%9A%D0%B0%D0%BA%D1%83%D1%8E%20%D0%B8%D0%BD%D0%B6%D0%B5%D0%BD%D0%B5%D1%80%D0%BD%D1%83%D1%8E%20%D0%B7%D0%B0%D0%B4%D0%B0%D1%87%D1%83%20%D1%80%D0%B0%D0%B7%D0%B1%D0%B8%D1%80%D0%B0%D0%B5%D1%82%20%D1%81%D1%82%D0%B0%D1%82%D1%8C%D1%8F%3F%2A%2A%0A%0A%0A%2A%2A%D0%A1%D0%B2%D1%8F%D0%B7%D0%B0%D0%BD%D0%BD%D1%8B%D0%B9%20%D0%BF%D1%80%D0%BE%D0%B5%D0%BA%D1%82%20NGR%20Softlab%2C%20%D0%B5%D1%81%D0%BB%D0%B8%20%D0%B5%D1%81%D1%82%D1%8C%2A%2A%0A%0A)
- [Рассказать об использовании инструмента](https://github.com/NGRsoftlab/.github/issues/new?title=%D0%9E%D0%BF%D1%8B%D1%82%20%D0%B8%D1%81%D0%BF%D0%BE%D0%BB%D1%8C%D0%B7%D0%BE%D0%B2%D0%B0%D0%BD%D0%B8%D1%8F&body=%3C%21--%20%D0%97%D0%B0%D1%8F%D0%B2%D0%BA%D0%B0%20%D0%B1%D1%83%D0%B4%D0%B5%D1%82%20%D0%BF%D1%83%D0%B1%D0%BB%D0%B8%D1%87%D0%BD%D0%BE%D0%B9.%20%D0%9D%D0%B5%20%D1%83%D0%BA%D0%B0%D0%B7%D1%8B%D0%B2%D0%B0%D0%B9%D1%82%D0%B5%20%D1%81%D0%B5%D0%BA%D1%80%D0%B5%D1%82%D1%8B%2C%20%D0%B4%D0%B0%D0%BD%D0%BD%D1%8B%D0%B5%20%D0%B7%D0%B0%D0%BA%D0%B0%D0%B7%D1%87%D0%B8%D0%BA%D0%BE%D0%B2%20%D0%B8%20%D0%B4%D0%B5%D1%82%D0%B0%D0%BB%D0%B8%20%D1%83%D1%8F%D0%B7%D0%B2%D0%B8%D0%BC%D0%BE%D1%81%D1%82%D0%B5%D0%B9.%20--%3E%0A%0A%2A%2A%D0%9F%D1%80%D0%BE%D0%B5%D0%BA%D1%82%20%D0%B8%20%D0%B2%D0%B5%D1%80%D1%81%D0%B8%D1%8F%2A%2A%0A%0A%0A%2A%2A%D0%9A%D0%B0%D0%BA%D1%83%D1%8E%20%D0%B7%D0%B0%D0%B4%D0%B0%D1%87%D1%83%20%D0%B2%D1%8B%20%D1%80%D0%B5%D1%88%D0%B0%D0%BB%D0%B8%3F%2A%2A%0A%0A%0A%2A%2A%D0%9A%D0%B0%D0%BA%20%D0%BF%D1%80%D0%B8%D0%BC%D0%B5%D0%BD%D0%B8%D0%BB%D0%B8%20%D0%B8%D0%BD%D1%81%D1%82%D1%80%D1%83%D0%BC%D0%B5%D0%BD%D1%82%3F%2A%2A%0A%0A%0A%2A%2A%D0%A7%D1%82%D0%BE%20%D0%B8%D0%B7%D0%BC%D0%B5%D0%BD%D0%B8%D0%BB%D0%BE%D1%81%D1%8C%3F%20%D0%94%D0%BE%D1%81%D1%82%D0%B0%D1%82%D0%BE%D1%87%D0%BD%D0%BE%20%D0%BE%D0%B1%D0%B5%D0%B7%D0%BB%D0%B8%D1%87%D0%B5%D0%BD%D0%BD%D0%BE%D0%B3%D0%BE%20%D0%BF%D1%80%D0%B8%D0%BC%D0%B5%D1%80%D0%B0.%2A%2A%0A%0A)

**Нашли баг?** Откройте [репозиторий проекта](https://github.com/orgs/NGRsoftlab/repositories) и проверьте README и Issues. Укажите версию, минимальный пример, ожидаемый и фактический результат.

**Безопасность** · Об уязвимостях сообщайте только по закрытому каналу проекта. Не публикуйте секреты и данные заказчиков.
<!-- feedback:end -->
