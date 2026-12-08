"""Discussion-group comments: AI filter + Option A proxy (bot repost with anketa card)."""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.types import CallbackQuery, Message

from app.config import get_settings
from app.database import async_session_factory
from app.models import CommentDecision, User
from app.services.comments_ai import add_strike, classify_comment, record_comment
from app.services.comment_proxy import publish_proxied_comment, touch_bot_heartbeat
from app.services.telegram_api import get_bot_username, send_message
from sqlalchemy import select

logger = logging.getLogger(__name__)
router = Router(name="comments")


async def _notify_reply_if_needed(message: Message) -> None:
    """If this is a reply to a proxied bot comment and author opted in — DM them."""
    reply = message.reply_to_message
    if reply is None or reply.from_user is None:
        return
    settings = get_settings()
    bot_id = (await message.bot.me()).id
    if reply.from_user.id != bot_id:
        return
    async with async_session_factory() as session:
        from app.models import GroupComment

        row = (
            await session.execute(
                select(GroupComment).where(
                    GroupComment.chat_id == message.chat.id,
                    GroupComment.telegram_message_id == reply.message_id,
                )
            )
        ).scalar_one_or_none()
        if row is None:
            return
        user = (
            await session.execute(select(User).where(User.telegram_id == row.telegram_user_id))
        ).scalar_one_or_none()
        if user is None or not user.comment_reply_notify:
            return
        lang = (user.language_code or "ru")[:2]
        text = (
            "Ti hanno risposto nel canale 💬 Apri la discussione."
            if lang == "it"
            else "Вам ответили в комментариях канала 💬 Откройте обсуждение."
        )
        try:
            await send_message(settings, user.telegram_id, text, disable_link_preview=True)
        except Exception:
            logger.exception("Failed to notify comment reply to %s", user.telegram_id)


@router.message(F.chat.type.in_({ChatType.GROUP, ChatType.SUPERGROUP}), ~F.is_automatic_forward)
async def on_group_comment(message: Message) -> None:
    if message.from_user is None or message.from_user.is_bot:
        return
    settings = get_settings()
    if settings.discussion_chat_id and message.chat.id != settings.discussion_chat_id:
        return

    # Keep heartbeat fresh while processing comments.
    try:
        async with async_session_factory() as session:
            await touch_bot_heartbeat(session)
    except Exception:
        logger.exception("heartbeat update failed")

    await _notify_reply_if_needed(message)

    text = (message.text or message.caption or "").strip()
    photo_id = None
    if message.photo:
        photo_id = message.photo[-1].file_id

    # Empty text without photo — ignore (stickers etc.).
    if not text and not photo_id:
        return

    should_delete, reason = await classify_comment(
        text or "[photo]",
        api_key=settings.translation_api_key,
        model=settings.openai_translate_model,
    )

    async with async_session_factory() as session:
        if should_delete:
            await record_comment(
                session,
                chat_id=message.chat.id,
                telegram_user_id=message.from_user.id,
                telegram_message_id=message.message_id,
                username=message.from_user.username,
                text=text or "[photo]",
                decision=CommentDecision.DELETE.value,
                reason=reason,
            )
            await add_strike(
                session,
                settings,
                telegram_user_id=message.from_user.id,
                chat_id=message.chat.id,
            )
            await session.commit()
            try:
                await message.delete()
            except Exception:
                logger.exception("Failed to delete harmful comment %s", message.message_id)
            return

        # Option A: delete original, bot reposts sanitized card (+ small avatar preview).
        bot_username = await get_bot_username(settings)
        display = (message.from_user.first_name or message.from_user.username or "Участник").strip()
        try:
            await message.delete()
        except Exception:
            logger.exception("Failed to delete original comment %s", message.message_id)
            return

        bot_mid = await publish_proxied_comment(
            session,
            settings,
            chat_id=message.chat.id,
            reply_to_message_id=message.reply_to_message.message_id if message.reply_to_message else None,
            author_telegram_id=message.from_user.id,
            author_display=display,
            text=text,
            attached_photo_file_id=photo_id,
            bot_username=bot_username,
        )
        await record_comment(
            session,
            chat_id=message.chat.id,
            telegram_user_id=message.from_user.id,
            telegram_message_id=bot_mid or message.message_id,
            username=message.from_user.username,
            text=text or "[photo]",
            decision=CommentDecision.KEEP.value,
            reason="proxied",
        )
        await session.commit()


@router.callback_query(F.data == "comment_notify_on")
async def on_comment_notify_opt_in(query: CallbackQuery) -> None:
    if query.from_user is None:
        return
    settings = get_settings()
    async with async_session_factory() as session:
        user = (
            await session.execute(select(User).where(User.telegram_id == query.from_user.id))
        ).scalar_one_or_none()
        if user is None:
            await query.answer("Откройте бота /start", show_alert=True)
            return
        user.comment_reply_notify = True
        session.add(user)
        await session.commit()
    lang = (query.from_user.language_code or "ru")[:2]
    tip = (
        "Ok! Ti avviserò delle risposte. Se non ricevi messaggi, apri il bot e premi Start."
        if lang == "it"
        else "Готово! Буду сообщать об ответах. Если бот молчит — откройте его и нажмите Start."
    )
    await query.answer(tip, show_alert=True)
    try:
        await send_message(
            settings,
            query.from_user.id,
            tip,
            disable_link_preview=True,
        )
    except Exception:
        # User hasn't started the bot — tip already shown in alert.
        pass
