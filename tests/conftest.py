from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql

import main
from config import get_settings


@pytest.fixture
def client(monkeypatch):
    settings = get_settings()
    schema = f"test_{uuid4().hex}"
    with psycopg.connect(**settings.connection_kwargs) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))

    def connect():
        return psycopg.connect(
            **settings.connection_kwargs, options=f"-csearch_path={schema}"
        )

    monkeypatch.setattr(main, "connect", connect)
    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        with psycopg.connect(**settings.connection_kwargs) as conn:
            conn.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
            )
