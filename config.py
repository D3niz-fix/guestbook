from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    postgres_host: str = "db"
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = "guestbook"
    postgres_user: str = "guestbook"
    postgres_password: SecretStr = Field(min_length=1)
    postgres_connect_timeout: int = Field(default=5, ge=1, le=60)
    greeting: str = "Добро пожаловать в гостевую книгу!"
    app_version: str = "1.0.0"

    @property
    def connection_kwargs(self) -> dict[str, str | int]:
        return {
            "host": self.postgres_host,
            "port": self.postgres_port,
            "dbname": self.postgres_db,
            "user": self.postgres_user,
            "password": self.postgres_password.get_secret_value(),
            "connect_timeout": self.postgres_connect_timeout,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
