"""
Configuration module for Chat AI Widget Backend
"""

import os
from pathlib import Path
from typing import List, Union

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Determine base directory and .env file path
# This ensures .env is found regardless of where the script is run from
BASE_DIR = Path(__file__).parent.parent.parent  # Go up from app/core/config.py to backend/
ENV_FILE = BASE_DIR / ".env"


class GlobalSettings(BaseSettings):
    """
    Project configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        extra="ignore",
    )

    project_name: str = Field(
        default="Chat AI Widget Backend", description="Project name"
    )
    backend_service_name: str = Field(
        default="chat_backend", description="Service name"
    )
    base_dir: str = Field(
        default=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    debug_mode: bool = Field(default=False, description="Debug mode")
    sql_debug_mode: bool = Field(default=False, description="SQL debug mode")

    assets_base_url: str = Field(
        default="http://localhost:8085", description="Assets base URL"
    )


class APISettings(BaseSettings):
    """
    API Provider configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="api_",
        extra="ignore",
    )

    version: str = Field(default="v1", description="API version")


class DatabaseSettings(BaseSettings):
    """
    Database configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="postgres_",
        extra="ignore",
    )

    user: str
    password: str
    db: str
    host: str = Field(default="127.0.0.1", description="PostgreSQL host")
    port: int = Field(default=5432, description="PostgreSQL port")

    @property
    def url(self):
        return (
            f"postgresql+asyncpg://{self.user}:{self.password}@"
            f"{self.host}:{self.port}/{self.db}"
        )


class MySQLSettings(BaseSettings):
    """
    MySQL database configuration settings for product catalog.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="mysql_",
        extra="ignore",
    )

    user: str = Field(..., description="MySQL user")
    password: str = Field(..., description="MySQL password")
    db: str = Field(..., description="MySQL database name")
    host: str = Field(default="127.0.0.1", description="MySQL host")
    port: int = Field(default=3306, description="MySQL port")

    @property
    def url(self):
        # Using mysql+aiomysql for async MySQL connection
        return (
            f"mysql+aiomysql://{self.user}:{self.password}@"
            f"{self.host}:{self.port}/{self.db}"
        )


class AISettings(BaseSettings):
    """
    AI configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="ai_",
        extra="ignore",
    )

    provider: str = Field(default="yandex")
    # store path as Path; allow environment override as string
    prompts_path: Path = Field(
        default=Path("app/services/prompts/base_prompt.yml"),
        description="Path to prompts YAML",
    )


class YandexAISettings(BaseSettings):
    """
    YandexGPT configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="yandex_gpt_",
        extra="ignore",
    )

    api_key: str
    folder_id: str
    model: str = Field(default="yandexgpt-lite")


class OllamaSettings(BaseSettings):
    """
    Ollama configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="ollama_",
        extra="ignore",
    )

    protocol: str = Field(default="http")
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=11434)
    model: str = Field(default="gpt-oss:20b")

    @property
    def url(self) -> str:
        return f"{self.protocol}://{self.host}:{self.port}"


class SecuritySettings(BaseSettings):
    """
    Security configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="security_",
        extra="ignore",
    )

    secret_key: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key",
    )
    algorithm: str = Field(default="HS256", description="Algorithm")
    access_token_expire_minutes: int = Field(
        default=30, description="Access token expire minutes"
    )
    # CORS
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:8080",
        description="CORS origins",
    )


class LoggingSettings(BaseSettings):
    """
    Logging configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="log_",
        extra="ignore",
    )

    level: str = Field(default="INFO", description="Log level")
    file: str = Field(default="logs/app.log", description="Log file")


class WebsocketSettings(BaseSettings):
    """
    Websocket configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="websocket_",
        extra="ignore",
    )

    timeout: int = Field(
        default=300, description="WebSocket timeout in seconds"
    )
    ping_interval: int = Field(
        default=30, description="WebSocket ping interval in seconds"
    )


class Settings(BaseSettings):
    """
    Base configuration settings class.
    """

    global_: GlobalSettings = GlobalSettings()
    api: APISettings = APISettings()
    db: DatabaseSettings = DatabaseSettings()
    products_db: MySQLSettings = MySQLSettings()
    ai: AISettings = AISettings()
    yandexai: YandexAISettings = YandexAISettings()
    ollama: OllamaSettings = OllamaSettings()
    security: SecuritySettings = SecuritySettings()
    log: LoggingSettings = LoggingSettings()
    ws: WebsocketSettings = WebsocketSettings()


settings = Settings()
