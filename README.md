# Гостевая книга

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
