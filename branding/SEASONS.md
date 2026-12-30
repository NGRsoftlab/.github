# Seasonal profile banners · Сезонное оформление

[Settings / Настройки](../scripts/seasons.json) · [Update project catalog](https://github.com/NGRsoftlab/.github/actions/workflows/catalog.yml)

The profile generator switches the banner and both greetings on the first successful refresh within a season. Once the season ends, it restores the original banner and removes the greetings. Dates recur annually, include both endpoints and use the configured time zone. The first matching entry wins.

## Выбор баннера

Измените поле `banner` в [scripts/seasons.json](../scripts/seasons.json) и сохраните изменение в `main`. Укажите название каталога без пути и расширения.

| Вариант | Предпросмотр |
| --- | --- |
| `snowflake` | ![Снежинка](../profile/assets/winter/snowflake/banner.png) |
| `tree` | ![Ёлка](../profile/assets/winter/tree/banner.png) |
| `ornaments` | ![Шары](../profile/assets/winter/ornaments/banner.png) |

## Настройки

- `enabled` — переключатель всех сезонных тем. Значение `false` возвращает стандартный вид при ближайшей успешной сборке. Не удаляйте скрипт или папку с картинками для отключения.
- `timezone` — часовой пояс для расчёта даты. Исходное значение — `Europe/Moscow`.
- `start` и `end` — месяц и день в формате `MM-DD`. Обе даты входят в период. Сезон `12-15` – `01-15` начинается 15 декабря и заканчивается 15 января включительно. С 16 января действует стандартное оформление.
- `en` и `ru` — по одной строке поздравления для каждой версии. Текст расположен в начале языкового раздела. HTML-комментарии `seasonal:start` и `seasonal:end` создаются автоматически.
- Чтобы добавить ещё один период, скопируйте объект в списке `seasons` и задайте его даты, тексты и баннер. При пересечении срабатывает первый подходящий период. Для нового баннера положите PNG размером 1920 × 464 в `profile/assets/winter/<name>/banner.png`. Используйте латинские строчные буквы, цифры, дефис или подчёркивание.

## Когда появится результат

[Существующий workflow](../.github/workflows/catalog.yml) запускается по изменениям в `scripts/**` в ветке `main`, по расписанию в 03:17 UTC и вручную через **Run workflow → main**. Если изменили только изображение, запустите workflow вручную. Расписание определяет время запуска, публикация может произойти позже. При ошибке получения данных каталога сохранится последняя опубликованная версия до успешной сборки.

Внешний вид меняется на [главной странице организации](https://github.com/NGRsoftlab) и в русской версии профиля. Корневой README, исходный [баннер](../profile/assets/banner.png), аватар и Social preview остаются прежними.

## Проверка

Из корня репозитория запустите тесты без обращения к сети.

```sh
python3 -B -m unittest discover -s tests -v
```

Тесты проверяют границы сезона, обратимость смены баннера, обе языковые версии и защиту от повторного добавления поздравлений. Для ручной проверки откройте профиль после успешного запуска и раскройте «Русский». На странице должен быть один общий баннер и по одному поздравлению в каждом языке.
