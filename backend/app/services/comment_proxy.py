"""Channel comment Option A: delete user message, bot reposts anonymized card."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import Settings
from app.models import Profile, ProfileStatus, User
from app.services.comment_avatar import ensure_comment_thumb, public_thumb_url
from app.services.comment_sanitize import sanitize_comment_text
from app.services.product_limits import get_setting, set_setting
from app.services.telegram_api import send_message, send_photo_file, send_photo_media, telegram_call

logger = logging.getLogger(__name__)


def _header(profile: Profile | None, fallback_name: str) -> str:
    if profile and (profile.name or "").strip() and profile.age >= 18:
        city = (profile.city or "").strip()
        base = f"{profile.name.strip()}, {profile.age}"
        return f"{base} · {city}" if city else base
    return fallback_name or "Участник"


async def load_user_profile(session: AsyncSession, telegram_id: int) -> tuple[User | None, Profile | None]:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user is None:
        return None, None
    pref = await session.execute(
        select(Profile)
        .where(Profile.user_id == user.id)
        .options(selectinload(Profile.photos))
    )
    return user, pref.scalar_one_or_none()


def comment_keyboard(
    settings: Settings,
    *,
    profile: Profile | None,
    bot_username: str | None,
) -> dict:
    rows: list[list[dict]] = []
    if profile is not None and profile.status in {
        ProfileStatus.QUEUED.value,
        ProfileStatus.PUBLISHED.value,
    }:
        startapp = f"catalog_{profile.id}"
        if bot_username:
            url = f"https://t.me/{bot_username}?startapp={startapp}"
        else:
            url = f"{settings.webapp_url.rstrip('/')}/?startapp={startapp}"
        rows.append([{"text": "Анкета", "url": url}])
    else:
        startapp = "profile"
        if bot_username:
            url = f"https://t.me/{bot_username}?startapp={startapp}"
        else:
            url = f"{settings.webapp_url.rstrip('/')}/?startapp={startapp}"
        rows.append(
            [{"text": "💛 Создай анкету — и тебе смогут написать", "url": url}]
        )
    rows.append(
        [{"text": "🔔 Сообщать мне об ответах", "callback_data": "comment_notify_on"}]
    )
    return {"inline_keyboard": rows}


async def _publish_with_small_avatar(
    settings: Settings,
    *,
    chat_id: int,
    caption: str,
    markup: dict,
    profile: Profile,
) -> dict:
    """Anketa photo as compact link-preview (prefer_small_media), not a full photo post.

    Fallback: send a 160×160 JPEG via sendPhoto so the thread still gets a tiny square,
    never the original full-size portrait.
    """
    thumb = await ensure_comment_thumb(settings, profile)
    preview_url = public_thumb_url(settings, profile.id) if thumb is not None else None

    if preview_url and thumb is not None:
        try:
            return await send_message(
                settings,
                chat_id,
                caption,
                reply_markup=markup,
                link_preview={
                    "url": preview_url,
                    "prefer_small_media": True,
                    "show_above_text": True,
                },
            )
        except Exception:
            logger.exception("Small link-preview failed; falling back to tiny sendPhoto")

    if thumb is not None:
        return await send_photo_file(
            settings,
            chat_id,
            thumb,
            caption=caption[:1024],
            reply_markup=markup,
        )

    return await send_message(
        settings,
        chat_id,
        caption,
        reply_markup=markup,
        disable_link_preview=True,
    )


async def publish_proxied_comment(
    session: AsyncSession,
    settings: Settings,
    *,
    chat_id: int,
    reply_to_message_id: int | None,
    author_telegram_id: int,
    author_display: str,
    text: str,
    attached_photo_file_id: str | None,
    bot_username: str | None,
) -> int | None:
    """Send bot comment card. Returns Telegram message_id of the bot post."""
    user, profile = await load_user_profile(session, author_telegram_id)
    cleaned = sanitize_comment_text(text)
    if not cleaned and not attached_photo_file_id:
        return None
    header = _header(profile, author_display)
    caption = f"<b>{header}</b>"
    if cleaned:
        caption = f"{caption}\n{cleaned}"
    markup = comment_keyboard(settings, profile=profile, bot_username=bot_username)

    try:
        if attached_photo_file_id:
            # User attached a photo → publish anonymously as a normal photo (Polina §3).
            payload = await send_photo_media(
                settings,
                chat_id,
                attached_photo_file_id,
                caption=caption[:1024],
                reply_markup=markup,
            )
        elif profile is not None:
            payload = await _publish_with_small_avatar(
                settings,
                chat_id=chat_id,
                caption=caption,
                markup=markup,
                profile=profile,
            )
        else:
            payload = await send_message(
                settings,
                chat_id,
                caption,
                reply_markup=markup,
                disable_link_preview=True,
            )
    except Exception:
        logger.exception("Failed to publish proxied comment")
        return None

    # Bind reply_to if Telegram accepted a separate call — already in same thread via discussion.
    _ = reply_to_message_id
    _ = user
    result = payload.get("result") or {}
    mid = result.get("message_id")
    return int(mid) if mid is not None else None


async def touch_bot_heartbeat(session: AsyncSession) -> None:
    from datetime import datetime, timezone

    await set_setting(session, "bot_heartbeat_at", datetime.now(timezone.utc).isoformat())
    await session.commit()


async def discussion_should_lock(session: AsyncSession, *, stale_seconds: int = 180) -> bool:
    from datetime import datetime, timezone

    raw = await get_setting(session, "bot_heartbeat_at", "")
    if not raw:
        return False
    try:
        ts = datetime.fromisoformat(raw)
    except ValueError:
        return False
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    age = (datetime.now(timezone.utc) - ts).total_seconds()
    return age > stale_seconds


async def set_discussion_locked(settings: Settings, *, locked: bool) -> None:
    if not settings.discussion_chat_id:
        return
    # When locked: nobody can send messages except admins.
    permissions = {
        "can_send_messages": not locked,
        "can_send_audios": not locked,
        "can_send_documents": not locked,
        "can_send_photos": not locked,
        "can_send_videos": not locked,
        "can_send_video_notes": not locked,
        "can_send_voice_notes": not locked,
        "can_send_other_messages": not locked,
        "can_add_web_page_previews": not locked,
    }
    try:
        await telegram_call(
            settings,
            "setChatPermissions",
            json={"chat_id": settings.discussion_chat_id, "permissions": permissions},
        )
    except Exception:
        logger.exception("setChatPermissions failed (locked=%s)", locked)
