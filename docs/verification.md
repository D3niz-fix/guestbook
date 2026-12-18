# Проверка работ

Проверено 18 декабря 2026 года. Локальный стенд: Docker Desktop, Linux-контейнеры.

## Воркшоп

[Состояние проекта](https://github.com/D3niz-fix/guestbook/tree/workshop) зафиксировано тегом workshop.
Ветка codex/containerize влита в main отдельным merge-коммитом.

- Образ собран командой docker compose up -d --build --wait.
- Приложение и PostgreSQL прошли healthcheck; на хост опубликован только порт приложения.
- Сообщение добавлено через POST /messages и прочитано через GET /messages.
- После docker compose down и повторного up сообщение осталось в базе.
- Секреты исключены из Git, все коммиты проверены на исходный пароль и типичные форматы токенов.
- В образе отсутствуют .env, .git, тесты и pytest; приложение работает с UID 999.
- Дамп базы восстановлен в отдельную тестовую БД, сообщение сохранилось.

## Капстоун

- [CI в pull request](https://github.com/D3niz-fix/guestbook/actions/runs/50316675258): Ruff, 15 тестов и приёмочная проверка Compose.
- [Публикация latest из main](https://github.com/D3niz-fix/guestbook/actions/runs/50316944300).
- [Сборка релиза v1.0.0](https://github.com/D3niz-fix/guestbook/actions/runs/50317020109).
- [Проверка изменений v1.1.0 в pull request](https://github.com/D3niz-fix/guestbook/actions/runs/50317141110): 16 тестов и приёмочная проверка.
- [Сборка релиза v1.1.0](https://github.com/D3niz-fix/guestbook/actions/runs/50317517185).
- [Образы в Packages](https://github.com/D3niz-fix/guestbook/pkgs/container/guestbook): latest, v1.0.0, v1.1.0 и теги коммитов.
- [Отдельный запуск выката и отката в Actions](https://github.com/D3niz-fix/guestbook/actions/runs/50317999559).

Доступ к образам v1.0.0 и v1.1.0 проверен без авторизации в GHCR.

## Локальный выкат и откат

Команда проверки:

```bash
uv run --locked python scripts/demo.py --report artifacts/rollback-local.json
```

Проект guestbook-demo, адрес http://127.0.0.1:8001.

| Шаг | Время, Москва | Версия | Проверено сообщений | Результат |
| --- | --- | --- | --- | --- |
| Первый запуск | 17:41:35 | 1.0.0 | 1 | health=ok |
| down/up | 17:41:51 | 1.0.0 | 1 | сообщение сохранилось |
| Обновление | 17:42:08 | 1.1.0 | 2 | новое сообщение добавлено |
| Откат | 17:42:19 | 1.0.0 | 2 | оба сообщения доступны, health=ok |

Исходный отчёт: [rollback-local.json](rollback-local.json).
Отчёт содержит время UTC, digest образов, идентификаторы контейнеров и результаты проверок.
В Actions такой же JSON доступен в артефакте rollback-report.

## Решение для защиты

Используется замена одного контейнера приложения по неизменяемому тегу релиза.
Для небольшой гостевой книги короткая пауза приемлема, а выкат и откат остаются простыми.
PostgreSQL не пересоздаётся при обновлении приложения. Оба релиза используют одну таблицу messages с одинаковыми столбцами.
Поэтому предыдущая версия читает сообщения, созданные новой: при откате достаточно вернуть образ, восстанавливать БД не требуется.
