from datetime import datetime, time, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy import select, update, delete, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert

from .models import (
    User,
    TelegramChat,
    Subscription,
    ScheduleCache,
    ScheduleChange,
    NotificationLog,
    BotSettings,
    SubscriberType,
    ChatType,
    NotificationType,
)


# ==================== USERS ====================

class UserCRUD:
    """CRUD операции для пользователей"""

    @staticmethod
    async def create_or_update(
            session: AsyncSession,
            user_id: int,
            username: Optional[str] = None,
            first_name: str = "Unknown"
    ) -> User:
        """Создать или обновить пользователя"""
        stmt = insert(User).values(
            user_id=user_id,
            username=username,
            first_name=first_name,
            last_interaction=datetime.utcnow()
        ).on_conflict_do_update(
            index_elements=['user_id'],
            set_={
                'username': username,
                'first_name': first_name,
                'last_interaction': datetime.utcnow(),
                'is_active': True
            }
        ).returning(User)

        result = await session.execute(stmt)
        await session.commit()
        return result.scalar_one()

    @staticmethod
    async def get(session: AsyncSession, user_id: int) -> Optional[User]:
        """Получить пользователя по ID"""
        stmt = select(User).where(User.user_id == user_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all_active(session: AsyncSession) -> List[User]:
        """Получить всех активных пользователей"""
        stmt = select(User).where(User.is_active == True)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def deactivate(session: AsyncSession, user_id: int) -> bool:
        """Деактивировать пользователя"""
        stmt = update(User).where(
            User.user_id == user_id
        ).values(is_active=False)

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

    @staticmethod
    async def update_interaction(session: AsyncSession, user_id: int) -> None:
        """Обновить время последнего взаимодействия"""
        stmt = update(User).where(
            User.user_id == user_id
        ).values(last_interaction=datetime.utcnow())

        await session.execute(stmt)
        await session.commit()


# ==================== TELEGRAM CHATS ====================

class TelegramChatCRUD:
    """CRUD операции для групп Telegram"""

    @staticmethod
    async def create(
            session: AsyncSession,
            chat_id: int,
            chat_type: ChatType,
            title: str,
            creator_user_id: int,
            thread_id: Optional[int] = None
    ) -> TelegramChat:
        """Создать новую группу"""
        chat = TelegramChat(
            chat_id=chat_id,
            chat_type=chat_type,
            title=title,
            thread_id=thread_id,
            creator_user_id=creator_user_id,
            is_active=True
        )

        session.add(chat)
        await session.commit()
        await session.refresh(chat)
        return chat

    @staticmethod
    async def get(session: AsyncSession, chat_id: int) -> Optional[TelegramChat]:
        """Получить группу по ID"""
        stmt = select(TelegramChat).where(TelegramChat.chat_id == chat_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all_active(session: AsyncSession) -> List[TelegramChat]:
        """Получить все активные группы"""
        stmt = select(TelegramChat).where(TelegramChat.is_active == True)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def update_title(
            session: AsyncSession,
            chat_id: int,
            title: str
    ) -> bool:
        """Обновить название группы"""
        stmt = update(TelegramChat).where(
            TelegramChat.chat_id == chat_id
        ).values(title=title)

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

    @staticmethod
    async def deactivate(session: AsyncSession, chat_id: int) -> bool:
        """Деактивировать группу (бот удален)"""
        stmt = update(TelegramChat).where(
            TelegramChat.chat_id == chat_id
        ).values(is_active=False)

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

    @staticmethod
    async def is_creator(
            session: AsyncSession,
            chat_id: int,
            user_id: int
    ) -> bool:
        """Проверить, является ли пользователь создателем"""
        stmt = select(TelegramChat).where(
            and_(
                TelegramChat.chat_id == chat_id,
                TelegramChat.creator_user_id == user_id
            )
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none() is not None


# ==================== SUBSCRIPTIONS ====================

class SubscriptionCRUD:
    """CRUD операции для подписок"""

    @staticmethod
    async def create(
            session: AsyncSession,
            subscriber_type: SubscriberType,
            subscriber_id: int,
            study_group: str,
            notification_time: time,
            thread_id: Optional[int] = None,
            notification_days: str = "0,1,2,3,4",
            notify_on_changes: bool = True
    ) -> Subscription:
        """Создать подписку"""
        subscription = Subscription(
            subscriber_type=subscriber_type,
            subscriber_id=subscriber_id,
            thread_id=thread_id,
            study_group=study_group,
            notification_time=notification_time,
            notification_days=notification_days,
            notify_on_changes=notify_on_changes,
            is_active=True
        )

        session.add(subscription)
        await session.commit()
        await session.refresh(subscription)
        return subscription

    @staticmethod
    async def get_by_subscriber(
            session: AsyncSession,
            subscriber_type: SubscriberType,
            subscriber_id: int,
            thread_id: Optional[int] = None
    ) -> Optional[Subscription]:
        """Получить подписку пользователя/чата"""
        conditions = [
            Subscription.subscriber_type == subscriber_type,
            Subscription.subscriber_id == subscriber_id,
        ]

        if thread_id is not None:
            conditions.append(Subscription.thread_id == thread_id)
        else:
            conditions.append(Subscription.thread_id.is_(None))

        stmt = select(Subscription).where(and_(*conditions))
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_study_group(
            session: AsyncSession,
            study_group: str,
            active_only: bool = True
    ) -> List[Subscription]:
        """Получить все подписки на учебную группу"""
        conditions = [Subscription.study_group == study_group]

        if active_only:
            conditions.append(Subscription.is_active == True)

        stmt = select(Subscription).where(and_(*conditions))
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_all_active(session: AsyncSession) -> List[Subscription]:
        """Получить все активные подписки"""
        stmt = select(Subscription).where(Subscription.is_active == True)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_active_study_groups(session: AsyncSession) -> List[str]:
        """Получить список всех отслеживаемых учебных групп"""
        stmt = select(Subscription.study_group).where(
            Subscription.is_active == True
        ).distinct()

        result = await session.execute(stmt)
        return [row[0] for row in result.all()]

    @staticmethod
    async def update(
            session: AsyncSession,
            subscription_id: int,
            **kwargs
    ) -> bool:
        """Обновить подписку"""
        stmt = update(Subscription).where(
            Subscription.id == subscription_id
        ).values(**kwargs)

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

    @staticmethod
    async def update_notification_time(
            session: AsyncSession,
            subscriber_type: SubscriberType,
            subscriber_id: int,
            notification_time: time,
            thread_id: Optional[int] = None
    ) -> bool:
        """Обновить время уведомлений"""
        conditions = [
            Subscription.subscriber_type == subscriber_type,
            Subscription.subscriber_id == subscriber_id,
        ]

        if thread_id is not None:
            conditions.append(Subscription.thread_id == thread_id)
        else:
            conditions.append(Subscription.thread_id.is_(None))

        stmt = update(Subscription).where(
            and_(*conditions)
        ).values(notification_time=notification_time)

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

    @staticmethod
    async def toggle_notifications(
            session: AsyncSession,
            subscription_id: int,
            enabled: bool
    ) -> bool:
        """Включить/выключить уведомления"""
        stmt = update(Subscription).where(
            Subscription.id == subscription_id
        ).values(is_active=enabled)

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

    @staticmethod
    async def toggle_change_notifications(
            session: AsyncSession,
            subscription_id: int,
            enabled: bool
    ) -> bool:
        """Включить/выключить уведомления об изменениях"""
        stmt = update(Subscription).where(
            Subscription.id == subscription_id
        ).values(notify_on_changes=enabled)

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

    @staticmethod
    async def delete(
            session: AsyncSession,
            subscriber_type: SubscriberType,
            subscriber_id: int,
            thread_id: Optional[int] = None
    ) -> bool:
        """Удалить подписку"""
        conditions = [
            Subscription.subscriber_type == subscriber_type,
            Subscription.subscriber_id == subscriber_id,
        ]

        if thread_id is not None:
            conditions.append(Subscription.thread_id == thread_id)
        else:
            conditions.append(Subscription.thread_id.is_(None))

        stmt = delete(Subscription).where(and_(*conditions))

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0


# ==================== SCHEDULE CACHE ====================

class ScheduleCacheCRUD:
    """CRUD операции для кэша расписания"""

    @staticmethod
    async def get(
            session: AsyncSession,
            study_group: str,
            date: datetime
    ) -> Optional[ScheduleCache]:
        """Получить кэш расписания"""
        stmt = select(ScheduleCache).where(
            and_(
                ScheduleCache.study_group == study_group,
                ScheduleCache.date == date.date(),
                ScheduleCache.expires_at > datetime.utcnow()
            )
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def set(
            session: AsyncSession,
            study_group: str,
            date: datetime,
            schedule_data: Dict[str, Any],
            schedule_hash: str,
            ttl_seconds: int = 1800
    ) -> ScheduleCache:
        """Сохранить расписание в кэш"""
        now = datetime.utcnow()
        expires_at = now + timedelta(seconds=ttl_seconds)

        # Используем upsert (insert on conflict)
        stmt = insert(ScheduleCache).values(
            study_group=study_group,
            date=date.date(),
            schedule_data=schedule_data,
            schedule_hash=schedule_hash,
            fetched_at=now,
            expires_at=expires_at
        ).on_conflict_do_update(
            index_elements=['study_group', 'date'],
            set_={
                'schedule_data': schedule_data,
                'schedule_hash': schedule_hash,
                'fetched_at': now,
                'expires_at': expires_at
            }
        ).returning(ScheduleCache)

        result = await session.execute(stmt)
        await session.commit()
        return result.scalar_one()

    @staticmethod
    async def delete_expired(session: AsyncSession) -> int:
        """Удалить устаревший кэш"""
        stmt = delete(ScheduleCache).where(
            ScheduleCache.expires_at < datetime.utcnow()
        )

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount

    @staticmethod
    async def get_week(
            session: AsyncSession,
            study_group: str,
            start_date: datetime
    ) -> List[ScheduleCache]:
        """Получить кэш на неделю"""
        end_date = start_date + timedelta(days=7)

        stmt = select(ScheduleCache).where(
            and_(
                ScheduleCache.study_group == study_group,
                ScheduleCache.date >= start_date.date(),
                ScheduleCache.date < end_date.date(),
                ScheduleCache.expires_at > datetime.utcnow()
            )
        ).order_by(ScheduleCache.date)

        result = await session.execute(stmt)
        return list(result.scalars().all())


# ==================== SCHEDULE CHANGES ====================

class ScheduleChangeCRUD:
    """CRUD операции для изменений расписания"""

    @staticmethod
    async def create(
            session: AsyncSession,
            study_group: str,
            change_date: datetime,
            old_data: Dict[str, Any],
            new_data: Dict[str, Any]
    ) -> ScheduleChange:
        """Записать изменение расписания"""
        change = ScheduleChange(
            study_group=study_group,
            change_date=change_date,
            old_data=old_data,
            new_data=new_data,
            detected_at=datetime.utcnow(),
            notified=False
        )

        session.add(change)
        await session.commit()
        await session.refresh(change)
        return change

    @staticmethod
    async def get_unnotified(
            session: AsyncSession,
            study_group: Optional[str] = None
    ) -> List[ScheduleChange]:
        """Получить неотправленные уведомления"""
        conditions = [ScheduleChange.notified == False]

        if study_group:
            conditions.append(ScheduleChange.study_group == study_group)

        stmt = select(ScheduleChange).where(
            and_(*conditions)
        ).order_by(ScheduleChange.detected_at)

        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def mark_as_notified(
            session: AsyncSession,
            change_id: int
    ) -> bool:
        """Отметить как отправленное"""
        stmt = update(ScheduleChange).where(
            ScheduleChange.id == change_id
        ).values(notified=True)

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0

    @staticmethod
    async def get_recent_changes(
            session: AsyncSession,
            study_group: str,
            days: int = 7
    ) -> List[ScheduleChange]:
        """Получить изменения за последние N дней"""
        since = datetime.utcnow() - timedelta(days=days)

        stmt = select(ScheduleChange).where(
            and_(
                ScheduleChange.study_group == study_group,
                ScheduleChange.detected_at >= since
            )
        ).order_by(ScheduleChange.detected_at.desc())

        result = await session.execute(stmt)
        return list(result.scalars().all())


# ==================== NOTIFICATION LOG ====================

class NotificationLogCRUD:
    """CRUD операции для логов уведомлений"""

    @staticmethod
    async def log(
            session: AsyncSession,
            subscription_id: int,
            notification_type: NotificationType,
            success: bool = True,
            error_message: Optional[str] = None
    ) -> NotificationLog:
        """Записать лог уведомления"""
        log = NotificationLog(
            subscription_id=subscription_id,
            notification_type=notification_type,
            sent_at=datetime.utcnow(),
            success=success,
            error_message=error_message
        )

        session.add(log)
        await session.commit()
        await session.refresh(log)
        return log

    @staticmethod
    async def get_stats(
            session: AsyncSession,
            subscription_id: int,
            days: int = 30
    ) -> Dict[str, Any]:
        """Получить статистику уведомлений"""
        since = datetime.utcnow() - timedelta(days=days)

        # Общее количество
        total_stmt = select(func.count()).select_from(NotificationLog).where(
            and_(
                NotificationLog.subscription_id == subscription_id,
                NotificationLog.sent_at >= since
            )
        )

        # Успешные
        success_stmt = select(func.count()).select_from(NotificationLog).where(
            and_(
                NotificationLog.subscription_id == subscription_id,
                NotificationLog.sent_at >= since,
                NotificationLog.success == True
            )
        )

        total_result = await session.execute(total_stmt)
        success_result = await session.execute(success_stmt)

        total = total_result.scalar()
        success = success_result.scalar()

        return {
            "total": total,
            "success": success,
            "failed": total - success,
            "success_rate": (success / total * 100) if total > 0 else 0
        }

    @staticmethod
    async def cleanup_old_logs(
            session: AsyncSession,
            days: int = 90
    ) -> int:
        """Удалить старые логи"""
        cutoff = datetime.utcnow() - timedelta(days=days)

        stmt = delete(NotificationLog).where(
            NotificationLog.sent_at < cutoff
        )

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount


# ==================== BOT SETTINGS ====================

class BotSettingsCRUD:
    """CRUD операции для настроек бота"""

    @staticmethod
    async def get(
            session: AsyncSession,
            key: str,
            default: Optional[str] = None
    ) -> Optional[str]:
        """Получить настройку"""
        stmt = select(BotSettings).where(BotSettings.key == key)
        result = await session.execute(stmt)
        setting = result.scalar_one_or_none()

        return setting.value if setting else default

    @staticmethod
    async def set(
            session: AsyncSession,
            key: str,
            value: str
    ) -> BotSettings:
        """Установить настройку"""
        stmt = insert(BotSettings).values(
            key=key,
            value=value
        ).on_conflict_do_update(
            index_elements=['key'],
            set_={'value': value}
        ).returning(BotSettings)

        result = await session.execute(stmt)
        await session.commit()
        return result.scalar_one()

    @staticmethod
    async def get_all(session: AsyncSession) -> Dict[str, str]:
        """Получить все настройки"""
        stmt = select(BotSettings)
        result = await session.execute(stmt)
        settings = result.scalars().all()

        return {s.key: s.value for s in settings}

    @staticmethod
    async def delete(session: AsyncSession, key: str) -> bool:
        """Удалить настройку"""
        stmt = delete(BotSettings).where(BotSettings.key == key)

        result = await session.execute(stmt)
        await session.commit()
        return result.rowcount > 0