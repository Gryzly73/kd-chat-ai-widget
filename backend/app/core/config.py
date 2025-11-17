"""
Configuration module for Chat AI Widget Backend
"""

import os
from pathlib import Path
from typing import List, Optional, Union
from urllib.parse import quote_plus

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class GlobalSettings(BaseSettings):
    """
    Project configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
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
        env_file=".env",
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
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="postgres_",
        extra="ignore",
    )

    user: str
    password: str
    db: str
    host: str = Field(default="127.0.0.1", description="PostgreSQL host")
    port: int = Field(default=5432, description="PostgreSQL port")

    # Connection pool settings
    pool_size: int = Field(default=20, description="Connection pool size")
    max_overflow: int = Field(
        default=30, description="Max overflow connections"
    )
    pool_timeout: int = Field(
        default=30, description="Pool timeout in seconds"
    )
    pool_recycle: int = Field(
        default=3600, description="Pool recycle time in seconds"
    )

    # Connection settings
    connect_timeout: int = Field(
        default=60, description="Connection timeout in seconds"
    )
    statement_timeout: int = Field(
        default=300000, description="Statement timeout in milliseconds"
    )

    # SSL settings
    ssl_mode: str = Field(
        default="prefer", description="SSL mode for connection"
    )

    @field_validator("user", "password", "db")
    @classmethod
    def validate_required_fields(cls, v):
        if not v or not v.strip():
            raise ValueError("Field cannot be empty")
        return v.strip()

    @property
    def url(self):
        # Escape special characters in password
        escaped_password = quote_plus(self.password)
        return (
            f"postgresql+asyncpg://{self.user}:{escaped_password}@"
            f"{self.host}:{self.port}/{self.db}"
        )


class MySQLSettings(BaseSettings):
    """
    MySQL database configuration settings for product catalog.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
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
        env_file=".env",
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
    speech_provider: str = Field(default="yandex")
    image_product_search_mode: str = Field(
        default="candidates",
        description="Image-to-product search strategy: keywords|candidates",
    )
    image_product_max_candidates: int = Field(
        default=5, description="Max product candidates provided by VLM"
    )
    image_product_max_synonyms: int = Field(
        default=2,
        description="Max synonym attempts per candidate in candidate search mode",
    )
    image_product_search_limit: int = Field(
        default=50,
        description="Max amount of products to fetch per candidate attempt",
    )
    image_product_min_results: int = Field(
        default=20,
        description="Min product cards before triggering keyword fallback",
    )


class YandexAISettings(BaseSettings):
    """
    YandexGPT configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="yandex_gpt_",
        extra="ignore",
    )

    api_key: str
    folder_id: str
    model: str = Field(default="yandexgpt-lite")


class YandexVisionSettings(BaseSettings):
    """
    Yandex Vision API configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="yandex_vision_",
        extra="ignore",
    )

    api_key: str = Field(..., description="Yandex Vision API key")
    folder_id: str = Field(..., description="Yandex folder ID")
    model: str = Field(default="gemma-3-27b-it", description="VLM model name")


class OllamaSettings(BaseSettings):
    """
    Ollama configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="ollama_",
        extra="ignore",
    )

    protocol: str = Field(default="http")
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=11434)
    model: str = Field(default="gemma3:12b")  # gpt-oss:20b
    vlm_model: str = Field(default="gemma3:12b")

    @property
    def url(self) -> str:
        return f"{self.protocol}://{self.host}:{self.port}"


class SecuritySettings(BaseSettings):
    """
    Security configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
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
        default="http://localhost:3000,http://localhost:8080,http://localhost:8085",
        description="CORS origins",
    )


class LoggingSettings(BaseSettings):
    """
    Logging configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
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
        env_file=".env",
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


class YandexSpeechSettings(BaseSettings):
    """
    Yandex speech configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="yandex_speech_",
        extra="ignore",
    )
    api_key: str = Field(..., description="Yandex speech API key")
    folder_id: str = Field(..., description="Yandex speech folder ID")
    api_timeout: int = Field(
        default=600, description="Yandex speech API timeout in seconds"
    )
    transcribe_url: str = Field(
        default="https://stt.api.cloud.yandex.net/speech/v1/stt:recognize",
        description="Yandex speech transcribe URL",
    )
    synthesize_url: str = Field(
        default="https://tts.api.cloud.yandex.net/speech/v1/tts:synthesize",
        description="Yandex speech synthesize URL",
    )


class OtherSpeechSettings(BaseSettings):
    """
    Speech configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="other_speech_",
        extra="ignore",
    )
    api_url: Optional[str] = Field(
        default=None, description="Other speech API URL"
    )
    api_timeout: int = Field(
        default=600, description="Other speech API timeout in seconds"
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
    yandex_vision: YandexVisionSettings = YandexVisionSettings()
    ollama: OllamaSettings = OllamaSettings()
    security: SecuritySettings = SecuritySettings()
    log: LoggingSettings = LoggingSettings()
    ws: WebsocketSettings = WebsocketSettings()
    yandex_speech: YandexSpeechSettings = YandexSpeechSettings()
    other_speech: OtherSpeechSettings = OtherSpeechSettings()


settings = Settings()
