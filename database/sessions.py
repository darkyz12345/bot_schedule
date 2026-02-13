from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from config import settings

# Создаем асинхронный движок
engine = create_async_engine(
    settings.database_url,
    echo=True,  # Логирование SQL-запросов (отключить в продакшене)
    pool_pre_ping=True,  # Проверка соединения перед использованием
)

# Фабрика сессий
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_session() -> AsyncSession:
    """Получить сессию БД"""
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    """Инициализация БД (создание таблиц)"""
    from .base import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)