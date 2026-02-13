from datetime import datetime, time
from typing import Optional
from sqlalchemy import (
    BigInteger, String, Boolean, Time, DateTime,
    Text, Integer, JSON, Enum, UniqueConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column
import enum

from .base import Base, TimestampMixin


class SubscriberType(enum.Enum):
    """Тип подписчика"""
    USER = "user"
    CHAT = "chat"


class ChatType(enum.Enum):
    """Тип чата"""
    GROUP = "group"
    SUPERGROUP = "supergroup"


class NotificationType(enum.Enum):
    """Тип уведомления"""
    DAILY_SCHEDULE = "daily_schedule"
    CHANGE_ALERT = "change_alert"
    ERROR = "error"


class User(Base, TimestampMixin):
    """Пользователи личных чатов"""
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    first_name: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_interaction: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    def __repr__(self):
        return f"<User(user_id={self.user_id}, username={self.username})>"


class TelegramChat(Base, TimestampMixin):
    """Группы Telegram"""
    __tablename__ = "telegram_chats"

    chat_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    chat_type: Mapped[ChatType] = mapped_column(Enum(ChatType), nullable=False)
    title: Mapped[str] = mapped_column(String(255))
    thread_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    creator_user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    def __repr__(self):
        return f"<TelegramChat(chat_id={self.chat_id}, title={self.title})>"


class Subscription(Base, TimestampMixin):
    """Подписки на учебные группы"""
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subscriber_type: Mapped[SubscriberType] = mapped_column(
        Enum(SubscriberType),
        nullable=False
    )
    subscriber_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    thread_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    study_group: Mapped[str] = mapped_column(String(100), nullable=False)
    notification_time: Mapped[time] = mapped_column(Time, nullable=False)
    notification_days: Mapped[str] = mapped_column(
        String(20),
        default="0,1,2,3,4",  # пн-пт
        comment="Дни недели через запятую: 0=пн, 6=вс"
    )
    notify_on_changes: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    __table_args__ = (
        UniqueConstraint(
            'subscriber_type',
            'subscriber_id',
            'thread_id',
            'study_group',
            name='uq_subscription'
        ),
        Index('idx_active_subscriptions', 'is_active', 'study_group'),
    )

    def __repr__(self):
        return f"<Subscription(id={self.id}, study_group={self.study_group})>"


class ScheduleCache(Base):
    """Кэш расписания"""
    __tablename__ = "schedule_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    study_group: Mapped[str] = mapped_column(String(100), nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    schedule_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    schedule_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint('study_group', 'date', name='uq_schedule_cache'),
        Index('idx_cache_expiry', 'study_group', 'expires_at'),
    )

    def __repr__(self):
        return f"<ScheduleCache(study_group={self.study_group}, date={self.date})>"


class ScheduleChange(Base):
    """История изменений расписания"""
    __tablename__ = "schedule_changes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    study_group: Mapped[str] = mapped_column(String(100), nullable=False)
    change_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    old_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    new_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )
    notified: Mapped[bool] = mapped_column(Boolean, default=False)

    __table_args__ = (
        Index('idx_unnotified_changes', 'notified', 'study_group'),
    )

    def __repr__(self):
        return f"<ScheduleChange(study_group={self.study_group}, date={self.change_date})>"


class NotificationLog(Base):
    """Логирование уведомлений"""
    __tablename__ = "notification_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subscription_id: Mapped[int] = mapped_column(Integer, nullable=False)
    notification_type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType),
        nullable=False
    )
    sent_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index('idx_notification_stats', 'subscription_id', 'sent_at'),
    )

    def __repr__(self):
        return f"<NotificationLog(id={self.id}, type={self.notification_type})>"


class BotSettings(Base):
    """Глобальные настройки бота"""
    __tablename__ = "bot_settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)

    def __repr__(self):
        return f"<BotSettings(key={self.key})>"