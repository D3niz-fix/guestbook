import secrets

import pytest
from pydantic import ValidationError

from config import Settings


@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch):
    for field in Settings.model_fields:
        monkeypatch.delenv(field.upper(), raising=False)


def test_password_is_required():
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_empty_password_is_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, postgres_password="")


def test_password_is_hidden():
    password = secrets.token_hex(24)
    settings = Settings(_env_file=None, postgres_password=password)
    assert password not in repr(settings)
    assert settings.connection_kwargs["password"] == password


def test_environment_overrides_dotenv(tmp_path, monkeypatch):
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        f"POSTGRES_PASSWORD={secrets.token_hex(24)}\nPOSTGRES_HOST=db\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("POSTGRES_HOST", "127.0.0.1")
    settings = Settings(_env_file=dotenv)
    assert settings.postgres_host == "127.0.0.1"


@pytest.mark.parametrize("port", [0, 65536])
def test_invalid_port_is_rejected(port):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            postgres_password=secrets.token_hex(24),
            postgres_port=port,
        )
