# Гостевая книга

[![CI/CD](https://github.com/D3niz-fix/guestbook/actions/workflows/ci.yaml/badge.svg)](https://github.com/D3niz-fix/guestbook/actions/workflows/ci.yaml)

FastAPI и PostgreSQL. Основа — [guestbook-workshop](https://github.com/hexlet-education-track/guestbook-workshop).
История начинается с очищенной копии: учётные данные из исходника не переносились.

## Запуск

Нужны Docker Engine и Docker Compose v2.

```bash
cp .env.example .env
```

Заполните `POSTGRES_PASSWORD` в `.env` случайным паролем. Пустое значение запрещено.

```bash
docker compose up -d --build --wait
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/messages -H 'Content-Type: application/json' -d '{"author":"Денис","text":"Первое сообщение"}'
curl http://127.0.0.1:8000/messages
docker compose down
docker compose up -d --wait
curl http://127.0.0.1:8000/messages
```

Сообщение сохраняется в именованном томе `postgres_data`. Команда `down -v` удалит его.
Снаружи доступен только HTTP-порт приложения. PostgreSQL доступен контейнеру по имени `db`.
По умолчанию HTTP слушает `127.0.0.1:8000` на хосте. Для внешнего доступа задайте `APP_HOST=0.0.0.0`.

## API

| Метод | Путь | Результат |
| --- | --- | --- |
| GET | `/` | Приветствие |
| GET | `/health` | 200 при доступной БД, иначе 503 |
| GET | `/messages` | Сообщения, новые сверху |
| POST | `/messages` | Добавление `{"author":"...","text":"..."}` |

Swagger: http://127.0.0.1:8000/docs.

## Разработка

```bash
uv sync --locked
docker compose up -d --wait db
docker compose up -d --build --wait app
```

Python закреплён в `.python-version`, версии всех зависимостей — в `uv.lock`.
Настройки читает `config.py`. Пароль обязателен и скрывается при выводе модели настроек.
`.env` исключён из Git и контекста Docker. Для запуска Python вне Docker нужно отдельно обеспечить доступ к PostgreSQL и задать `POSTGRES_HOST` и `POSTGRES_PORT`.

## Проверки

Линтер и форматирование:

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
```

Тесты работают с настоящим PostgreSQL. Для каждого теста создаётся отдельная схема, после теста она удаляется.
Локальная тестовая БД запускается отдельно от рабочего стека; порт 5433 открывается только на loopback:

```bash
docker run -d --name guestbook-test-db --env-file .env -e POSTGRES_USER=guestbook -e POSTGRES_DB=guestbook -p 127.0.0.1:5433:5432 postgres:17.7-bookworm
docker exec guestbook-test-db pg_isready -U guestbook -d guestbook
POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=5433 uv run --locked pytest -q --basetemp=artifacts/pytest
docker rm -f guestbook-test-db
```

Запускайте pytest после успешного pg_isready. В PowerShell переменные задаются через `$env:POSTGRES_HOST` и `$env:POSTGRES_PORT`.
Удаление guestbook-test-db завершает только тестовый стенд.

Проверка рабочего стека и сохранности сообщения:

```bash
uv run --locked python scripts/smoke.py --write-state artifacts/message.json
docker compose down
docker compose up -d --wait
uv run --locked python scripts/smoke.py --check-state artifacts/message.json
```

## CI/CD и релизы

[CI/CD](https://github.com/D3niz-fix/guestbook/actions/workflows/ci.yaml) запускается на push и pull_request.
Задание check выполняет Ruff, pytest и сборку Compose с приёмочной проверкой down/up.
Задание publish зависит от check. Ветки и pull request не публикуют образы; main публикует latest.
Git-тег vX.Y.Z публикует одноимённый образ, если версия совпала с pyproject.toml и коммит входит в main.
Каждый опубликованный образ также получает тег sha-коммита. Теги релизов не перезаписываются.

```bash
git switch main
git pull --ff-only
git tag -a v1.0.0 -m 'Релиз 1.0.0'
git push origin v1.0.0
```

Для следующего релиза обновляются версия в pyproject.toml и config.py, uv.lock и CHANGELOG.md.
После merge в main создаётся новый тег. Публикация использует GITHUB_TOKEN с packages:write, отдельный токен в репозиторий не добавляется.
Образы: [ghcr.io/d3niz-fix/guestbook](https://github.com/D3niz-fix/guestbook/pkgs/container/guestbook).

## Выкат и откат

Выкат выполняется по конкретному тегу образа. Compose заменяет контейнер приложения и ждёт healthcheck.
PostgreSQL остаётся запущенным. Такая схема подходит небольшому сервису и допускает короткую паузу при замене контейнера.
При ошибке возвращается предыдущий тег. Схема messages в релизах одинаковая, поэтому обе версии читают одни данные.
Команды выката, отката, резервного копирования и восстановления: [RUNBOOK.md](RUNBOOK.md).

Сценарий проверки двух опубликованных образов:

```bash
uv run --locked python scripts/demo.py --previous v1.0.0 --current v1.1.0
```

Это отдельный локальный стенд на http://127.0.0.1:8001. Внешний сервер в проект не входит.
Тот же сценарий доступен в [Release demo](https://github.com/D3niz-fix/guestbook/actions/workflows/demo.yaml).
Отчёт сохраняет версии, digest образов и результат проверки сообщений после рестарта, обновления и отката.

## Работы

- [Воркшоп: uv, Docker, Compose и конфигурация](https://github.com/D3niz-fix/guestbook/tree/workshop) — тег workshop, ветка codex/containerize влита merge-коммитом в main.
- [Капстоун: CI/CD, версии и эксплуатация](https://github.com/D3niz-fix/guestbook) — основная ветка, релизы и документация.

Результаты выполненных проверок, ссылки на Actions и отчёт об откате: [docs/verification.md](docs/verification.md).
