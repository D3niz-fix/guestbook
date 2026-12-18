import psycopg
import pytest

import main
from config import get_settings


def test_index(client):
    assert client.get("/").json() == {"message": get_settings().greeting}


def test_version_header(client):
    response = client.get("/")
    assert response.headers["X-App-Version"] == get_settings().app_version


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "version": get_settings().app_version,
    }


def test_empty_guestbook(client):
    assert client.get("/messages").json() == []


def test_messages_are_returned_newest_first(client):
    messages = [
        {"author": "Денис", "text": "Первое сообщение"},
        {"author": "Гость", "text": "Второе сообщение"},
    ]
    for message in messages:
        response = client.post("/messages", json=message)
        assert response.status_code == 200
        assert response.json() == {"ok": True}
    assert client.get("/messages").json() == messages[::-1]


def test_sql_is_saved_as_plain_text(client):
    message = {"author": "O'Connor", "text": "'); DROP TABLE messages; --"}
    assert client.post("/messages", json=message).status_code == 200
    assert client.get("/messages").json() == [message]
    assert (
        client.post(
            "/messages", json={"author": "Гость", "text": "Таблица на месте"}
        ).status_code
        == 200
    )


@pytest.mark.parametrize(
    "message",
    [{"author": "Гость"}, {"text": "Привет"}, {"author": None, "text": "Привет"}],
)
def test_invalid_message_is_rejected(client, message):
    assert client.post("/messages", json=message).status_code == 422
    assert client.get("/messages").json() == []


def test_health_reports_database_failure(client, monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("unavailable")

    monkeypatch.setattr(main, "connect", unavailable)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.headers["X-App-Version"] == get_settings().app_version
    assert response.json() == {"detail": "Database unavailable"}
