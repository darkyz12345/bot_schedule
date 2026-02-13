from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

class Base(DeclarativeBase):
    """Base class for all database models."""
    ...

class TimestampMixin:
    """Mixin for timestamp columns."""
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, nullable=False)