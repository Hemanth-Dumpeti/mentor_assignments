"""Application configuration, loaded from environment variables / .env file."""
from typing import Optional

from pydantic import SecretStr
from sqlalchemy.engine import URL, make_url
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Event & Workshop Registration API"
    app_version: str = "1.0.0"
    environment: str = "development"

    log_level: str = "INFO"
    log_to_file: bool = True
    log_file: str = "logs/app.log"

    min_participant_age: int = 10
    max_participant_age: int = 100

    # Sensitive value: SecretStr never shows up in repr()/logs. Optional.
    api_key: Optional[SecretStr] = None

    # ---- Database (MySQL by default) ----
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "root"
    db_password: SecretStr = SecretStr("")
    db_name: str = "event_manager"
    database_url: Optional[SecretStr] = None  # full URL override (contains a password)
    db_echo: bool = False
    auto_create_tables: bool = True
    seed_sample_data: bool = True

    @property
    def sqlalchemy_url(self) -> URL:
        if self.database_url:
            return make_url(self.database_url.get_secret_value())
        return URL.create("mysql+pymysql", username=self.db_user,
                          password=self.db_password.get_secret_value() or None,
                          host=self.db_host, port=self.db_port, database=self.db_name,
                          query={"charset": "utf8mb4"})

    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")


settings = Settings()
