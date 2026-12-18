# Эксплуатация

Команды выполняются из каталога репозитория в Bash. На Windows подходит Git Bash.
Нужны Docker Compose v2 и заполненный файл .env. Python нужен только для скриптов проверки.

## Проверка состояния

```bash
docker compose ps
curl --fail http://127.0.0.1:8000/health
docker compose logs --tail=100 app
docker compose logs --tail=100 db
docker compose exec db sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Ответ health должен содержать status=ok и ожидаемую версию. Ошибка БД даёт HTTP 503.
Сначала проверьте состояние db, место на диске и логи. restart сам по себе не исправит неверные реквизиты.

## Выкат версии

Перед обновлением сделайте резервную копию. Дождитесь зелёного CI/CD для нужного тега.

```bash
export APP_IMAGE=ghcr.io/d3niz-fix/guestbook:v1.0.0
docker compose pull app
docker compose up -d --no-build --wait --wait-timeout 120
uv run --locked python scripts/smoke.py --expect-version 1.0.0 --write-state artifacts/before-release.json
export APP_IMAGE=ghcr.io/d3niz-fix/guestbook:v1.1.0
docker compose pull app
docker compose up -d --no-build --wait --wait-timeout 120 app
uv run --locked python scripts/smoke.py --expect-version 1.1.0 --check-state artifacts/before-release.json
```

После успешного выката сохраните выбранный APP_IMAGE в .env.
Команды обновляют только контейнер приложения; БД и том продолжают работать.
При неудаче healthcheck переходите к откату. Compose не откатывает образ автоматически.

## Откат

```bash
export APP_IMAGE=ghcr.io/d3niz-fix/guestbook:v1.0.0
docker compose pull app
docker compose up -d --no-build --wait --wait-timeout 120 app
uv run --locked python scripts/smoke.py --expect-version 1.0.0 --check-state artifacts/before-release.json
docker compose ps
```

Сохраните v1.0.0 в APP_IMAGE в .env. Том БД не удаляется.
Не используйте latest для воспроизводимого выката. Опубликованные теги не перемещаются.

## Резервная копия и восстановление

```bash
mkdir -p backups
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > backups/guestbook.dump
test -s backups/guestbook.dump
docker compose exec -T db pg_restore --list < backups/guestbook.dump
```

Скопируйте дамп на отдельный диск или сервер. Каталог backups исключён из Git и Docker.
Перед восстановлением остановите запись. Следующая команда заменяет текущую схему и данные содержимым дампа.

```bash
docker compose stop app
docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --single-transaction' < backups/guestbook.dump
docker compose up -d --no-build --wait app
curl --fail http://127.0.0.1:8000/health
```

## База недоступна

Проверьте healthcheck и логи db. При нехватке диска освободите место вне тома БД.
После устранения причины выполните docker compose restart app и проверьте health.
POSTGRES_PASSWORD при первом запуске задаёт пароль пользователя в новой БД.
Изменение только .env не меняет пароль в существующем томе: реквизиты БД и приложения нужно менять согласованно.

## Совместимость и ограничения

В v1.0.0 и v1.1.0 используется одна таблица messages(id, author, text).
Новая версия не меняет её структуру и формат записей. Откат приложения читает сообщения обеих версий.
CREATE TABLE IF NOT EXISTS нужен только для первого запуска; это не механизм миграций.
Дальнейшие изменения схемы должны сначала добавлять совместимые поля, затем переводить код; удаление старых полей требует отдельного релиза.

Стратегия выката — замена одного контейнера приложения с проверкой готовности.
Для небольшой гостевой книги допустима короткая пауза при перезапуске.
Для внешнего стенда APP_HOST задаётся явно, перед приложением нужен HTTPS-прокси.
PostgreSQL наружу не публикуется. Версия PostgreSQL при откате приложения не меняется.
Не запускайте down -v на рабочем стенде: это удалит сообщения.

## Повторение демонстрации

```bash
uv run --locked python scripts/demo.py
docker compose --env-file .env --env-file artifacts/demo-image.env -p guestbook-demo ps
```

Скрипт поднимает отдельный проект guestbook-demo на порту 8001, проверяет down/up,
выкатывает v1.1.0, добавляет сообщение и возвращает v1.0.0.
После каждой операции он проверяет версию и сохранность сообщений.
Отчёт записывается в artifacts/rollback.json. В конце остаётся запущен v1.0.0.
На GitHub тот же сценарий запускается вручную через Actions → Release demo.
