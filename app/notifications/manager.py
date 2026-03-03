"""
Processes detection results and triggers notifications.

Applies decision logic (confidence thresholds or similar), saves screenshots
of frames containing target objects, and logs or emits notifications.

Can be extended to support persistent history, reporting, or external alert integrations.
"""

import cv2
from typing import Dict, Optional
from datetime import datetime, timezone
import time

from app.cfg.app_config import USE_TELEGRAM, USE_DISCORD, USE_DB, COOLDOWN, MIN_CHANGE_INTERVAL, SAVE_SCREENSHOTS
from app.cfg.app_classes import SecurityEvent, RateLimitState

from app.notifications.discord.notifier import DiscordNotifier
from app.notifications.telegram.notifier import TelegramNotifier
from config import SCREENSHOTS_DIR
from app.notifications.core.dependencies import repo
from app.database import SessionLocal
from app.models import Event

# импорт settings_manager для настроек
try:
    from config.settings_manager import get_settings
    SETTINGS_AVAILABLE = True
except ImportError:
    SETTINGS_AVAILABLE = False
    print("[NotificationManager] settings_manager not available, using .env defaults")


class NotificationManager:
    def __init__(
            self,
             use_telegram: bool = USE_TELEGRAM,
             use_discord: bool = USE_DISCORD,
             use_db: bool = USE_DB,
            min_interval_sec: int = COOLDOWN,
            min_change_interval_sec: int = MIN_CHANGE_INTERVAL,
    ):
        self.res_dir = SCREENSHOTS_DIR
        self.res_dir.mkdir(parents=True, exist_ok=True)

        self.repository = repo

        # Defaults из .env
        self._default_use_telegram = use_telegram
        self._default_use_discord = use_discord
        self._default_use_db = use_db

        #interval mit COOLDOWN
        self.min_interval_sec = min_interval_sec
        self.min_change_interval_sec = min_change_interval_sec
        self._rate_limit_state: Dict[str, RateLimitState] = {}

        # Кеш для настроек
        self._settings_cache: Optional[Dict] = None
        self._settings_cache_time: float = 0
        self._settings_cache_ttl: float = 5.0  # обновляется раз в 5 секунд

        # настройками контролируем только использование
        self.telegram_notifier = TelegramNotifier()
        self.discord_notifier = DiscordNotifier()

    def _get_current_settings(self) -> Dict[str, bool]:
        now = time.time()

        if self._settings_cache and (now - self._settings_cache_time) < self._settings_cache_ttl:
            return self._settings_cache

        if SETTINGS_AVAILABLE:
            try:
                settings = get_settings()
                self._settings_cache = {
                    "USE_TELEGRAM": settings.get("USE_TELEGRAM", self._default_use_telegram),
                    "USE_DISCORD": settings.get("USE_DISCORD", self._default_use_discord),
                    "USE_DB": settings.get("USE_DB", self._default_use_db),
                }
                self._settings_cache_time = now
                return self._settings_cache
            except Exception as e:
                print(f"[NotificationManager] Failed to read settings: {e}")

        return {
            "USE_TELEGRAM": self._default_use_telegram,
            "USE_DISCORD": self._default_use_discord,
            "USE_DB": self._default_use_db,
        }

    def process_event (self, event: SecurityEvent):
        timestamp_str = event.captured_at.strftime("%Y%m%d_%H%M%S")
        filename = f"screenshot_{event.source_id}_{timestamp_str}_{event.event_id[:8]}.jpg"
        filepath = self.res_dir / filename

        event.saved_path = filepath
        self._print_event(event)
        if SAVE_SCREENSHOTS:
            self._save_screenschot(event, filepath)


        # стоит ли сейчас отправлять уведомления?
        if not self._should_send_notifications(event):
            event.clear_memory()
            return

        #Если дошли до сюда — отправляем уведомления во все нужные каналы
        self._dispatch_notifications(event)

        #Обновляем состояние rate-limit для этого source_id
        self._update_rate_limit_state(event)

        # Освобождаем память после обработки
        event.clear_memory()

    def _print_event(self, event: SecurityEvent):
        print(event.to_log_dict())

    def _save_screenschot(self, event: SecurityEvent, filepath: str):
        if event.image is None:
            return

        screenshots_dir = self.res_dir
        screenshots_dir.mkdir(parents=True, exist_ok=True)

        success = cv2.imwrite(str(filepath), event.image)

        if success:
            event.saved_path = str(filepath)
            print(f"✓ Screenshot saved to: {filepath}")
        else:
            print(f"✗ Failed to save screenshot: {filepath}")

    def _get_detection_count(self, event: SecurityEvent) -> int:
        """
        Возвращает количество детекций для события.
        Сначала пытается взять event.count, иначе считает по длине списка.
        """
        # У SecurityEvent у тебя уже есть свойство .count, так что этого в принципе достаточно:
        return event.count

    def _should_send_notifications(self, event: SecurityEvent) -> bool:
        """
        Решает, нужно ли сейчас отправлять уведомления по этому событию.

        Логика:
        1. Если это первое событие от источника → отправить
        2. Если прошло >= min_interval_sec с последней отправки → отправить
        3. Если количество детекций изменилось И прошло >= min_change_interval_sec → отправить
        4. Иначе → пропустить (rate limit)
        """
        source_id = event.source_id
        current_count = self._get_detection_count(event)

        # Берём время с кадра, а если вдруг его нет — текущее время
        now = event.captured_at or datetime.now(timezone.utc)
        state = self._rate_limit_state.get(source_id)

        print(f"[DEBUG] source_id={source_id}, current_count={current_count}")

        # Первое событие от этого источника
        if state is None:
            print(f"[DEBUG] State is None → SEND")
            return True

        elapsed = (now - state.last_sent_at).total_seconds()
        print(f"[DEBUG] last_count={state.last_detection_count}, elapsed={elapsed:.1f}s")

        # Прошло достаточно времени с последней отправки
        if elapsed >= self.min_interval_sec:
            print(f"[DEBUG] Time elapsed ({elapsed:.1f}s >= {self.min_interval_sec}s) → SEND")
            return True

        # Количество изменилось, НО должно пройти хотя бы min_change_interval_sec секунд
        if current_count != state.last_detection_count:
            if elapsed >= self.min_change_interval_sec:
                print(f"[DEBUG] Count changed ({state.last_detection_count} → {current_count}) AND {elapsed:.1f}s passed → SEND")
                return True
            else:
                print(f"[DEBUG] Count changed but only {elapsed:.1f}s passed (need {self.min_change_interval_sec}s) → SKIP")
                return False

        print(f"[DEBUG] Rate limited → SKIP")
        return False

    def _update_rate_limit_state(self, event: SecurityEvent) -> None:
        """
        Обновляет информацию о последней отправке для данного source_id.
        Вызываем ТОЛЬКО после того, как реально отправили уведомления.
        """
        source_id = event.source_id
        count = self._get_detection_count(event)
        now = event.captured_at or datetime.now(timezone.utc)

        self._rate_limit_state[source_id] = RateLimitState(
            last_sent_at=now,
            last_detection_count=count,
        )

    def _dispatch_notifications(self, event: SecurityEvent) -> None:
        """
           Находит все профили и для каждого показывает,
           куда бы мы отправили уведомление (Telegram / Discord).
           Пока только print, без реальной отправки.
        """

        # актуальные настройки из JSON
        settings = self._get_current_settings()
        use_telegram = settings["USE_TELEGRAM"]
        use_discord = settings["USE_DISCORD"]
        use_db = settings["USE_DB"]

        if not use_telegram and not use_discord and not use_db:
            print("[NotificationManager] All notification channels disabled. Skipping.")
            return

        # Берём вообще все профили — пока нет подписок и enabled
        profiles = self.repository.all_profiles()

        if not profiles:
            print("[NotificationManager] No user profiles found. Nothing to notify.")
            return

        print(f"[NotificationManager] Found {len(profiles)} profile(s). Dispatching notifications...")

        for profile in profiles:
            # Save data before session closes
            user_id = profile.id
            date_format = profile.date_format
            all_chats = list(profile.chats) if profile.chats else []
            telegram_chats = [chat for chat in all_chats if chat.platform == 'telegram']
            discord_chats = [chat for chat in all_chats if chat.platform == 'discord']

            # Telegram-чаты пользователя
            if use_telegram and telegram_chats:
                tg_chat_ids = [chat.chat_id for chat in telegram_chats]
                print(
                    f"[NotificationManager] Would send TELEGRAM notification "
                    f"to user_id={user_id}, chats={tg_chat_ids}"
                )
                # Pass date_format instead of profile to avoid DetachedInstanceError
                for chat in telegram_chats:
                    if chat.is_enabled:
                        self.telegram_notifier.send_event(event=event, chat_id=chat.chat_id, date_format=date_format)


            # Discord-чаты пользователя
            if use_discord and discord_chats:
                dc_chat_ids = [chat.chat_id for chat in discord_chats]
                print(
                    f"[NotificationManager] Would send DISCORD notification "
                    f"to user_id={user_id}, channels={dc_chat_ids}"
                )
                for chat in discord_chats:
                    if chat.is_enabled:
                        self.discord_notifier.send_event(event=event, channel_id=chat.chat_id, date_format=date_format)
        # лог в БД
        if use_db:
            self._save_event_to_db(event)

    def _save_event_to_db(self, event: SecurityEvent) -> None:
        """
        Save security event to database.
        Creates Event record with detection count and metadata.
        """
        session = SessionLocal()
        try:
            db_event = Event(
                event_id=event.event_id,
                source_id=event.source_id,
                captured_at=event.captured_at,
                timestamp=event.timestamp,
                detections_count=event.count,
                model_name=event.model_name,
                saved_path=str(event.saved_path) if event.saved_path else None
            )
            session.add(db_event)

            session.commit()
            print(f"[NotificationManager] Event {event.event_id} saved to database")
        except Exception as e:
            session.rollback()
            print(f"[NotificationManager] Failed to save event to DB: {e}")
        finally:
            session.close()

