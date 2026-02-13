from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Настройки приложения"""

    # Database
    db_host: str = Field(alias='DB_HOST')
    db_port: int = Field(alias='DB_PORT')
    db_user: str = Field(alias='DB_USER')
    db_password: str = Field(alias='DB_PASSWORD')
    db_name: str = Field(alias='DB_NAME')

    # Telegram
    bot_token: str = Field(alias='BOT_TOKEN')

    # API
    schedule_api_url: str = Field(alias='SCHEDULE_API_URL')

    # Settings
    check_interval: int = Field(alias='CHECK_INTERVAL')
    cache_ttl: int = Field(alias='CACHE_TTL')
    timezone: str = Field(alias='TIMEZONE')

    class Config:
        env_file = '.env'
        env_file_encoding = 'utf-8'

    @property
    def database_url(self) -> str:
        """PostgreSQL URL для SQLAlchemy"""
        return f'postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}'

    @property
    def database_url_sync(self) -> str:
        """Синхронный URL для Alembic"""
        return f'postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}'


settings = Settings()