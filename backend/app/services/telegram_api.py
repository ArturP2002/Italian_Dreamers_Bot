"""Thin Telegram Bot API client (httpx) used by API and scheduler."""

from __future__ import annotations

import json
import logging
from contextlib import ExitStack
from pathlib import Path
from typing import Any

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)


class TelegramApiError(Exception):
    def __init__(self, message: str, *, response: dict | None = None):
        super().__init__(message)
        self.response = response


def _is_placeholder_token(token: str) -> bool:
    return not token or token.startswith("0000000000")


async def telegram_call(
    settings: Settings,
    method: str,
    *,
    json: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    files: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if _is_placeholder_token(settings.bot_token):
        logger.info("Skip Telegram %s: placeholder bot token", method)
        return {"ok": True, "result": {"message_id": 0}, "skipped": True}

    url = f"https://api.telegram.org/bot{settings.bot_token}/{method}"
    async with httpx.AsyncClient(timeout=180.0 if files else 60.0) as client:
        if files:
            response = await client.post(url, data=data or {}, files=files)
        else:
            response = await client.post(url, json=json or {})
        payload = response.json()
    if not payload.get("ok"):
        raise TelegramApiError(
            f"Telegram {method} failed: {payload.get('description', response.status_code)}",
            response=payload,
        )
    return payload


async def send_message(
    settings: Settings,
    chat_id: int,
    text: str,
    *,
    reply_markup: dict | None = None,
    parse_mode: str | None = "HTML",
    disable_link_preview: bool = False,
    link_preview: dict[str, Any] | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {"chat_id": chat_id, "text": text}
    if parse_mode:
        body["parse_mode"] = parse_mode
    if reply_markup:
        body["reply_markup"] = reply_markup
    if disable_link_preview:
        body["link_preview_options"] = {"is_disabled": True}
    elif link_preview:
        body["link_preview_options"] = link_preview
    return await telegram_call(settings, "sendMessage", json=body)


async def download_file_bytes(settings: Settings, file_id: str) -> bytes | None:
    """Download a Telegram file_id to raw bytes (for building local thumbs)."""
    if _is_placeholder_token(settings.bot_token) or not file_id:
        return None
    try:
        meta = await telegram_call(settings, "getFile", json={"file_id": file_id})
        file_path = (meta.get("result") or {}).get("file_path")
        if not file_path:
            return None
        url = f"https://api.telegram.org/file/bot{settings.bot_token}/{file_path}"
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content
    except Exception:
        logger.exception("download_file_bytes failed for %s", file_id[:24])
        return None


def _stars_invoice_body(
    *,
    title: str,
    description: str,
    payload: str,
    stars_amount: int,
    label: str | None = None,
    subscription_period: int | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "title": title[:32],
        "description": description[:255],
        "payload": payload[:128],
        "currency": "XTR",
        "provider_token": "",
        "prices": [{"label": label or title[:32], "amount": stars_amount}],
    }
    if subscription_period:
        body["subscription_period"] = int(subscription_period)
    return body


async def send_invoice_stars(
    settings: Settings,
    chat_id: int,
    *,
    title: str,
    description: str,
    payload: str,
    stars_amount: int,
    label: str | None = None,
    subscription_period: int | None = None,
) -> dict[str, Any]:
    body = _stars_invoice_body(
        title=title,
        description=description,
        payload=payload,
        stars_amount=stars_amount,
        label=label,
        subscription_period=subscription_period,
    )
    body["chat_id"] = chat_id
    return await telegram_call(settings, "sendInvoice", json=body)


async def create_invoice_link_stars(
    settings: Settings,
    *,
    title: str,
    description: str,
    payload: str,
    stars_amount: int,
    label: str | None = None,
    subscription_period: int | None = None,
) -> str:
    """Invoice URL for Telegram.WebApp.openInvoice (Mini App)."""
    body = _stars_invoice_body(
        title=title,
        description=description,
        payload=payload,
        stars_amount=stars_amount,
        label=label,
        subscription_period=subscription_period,
    )
    resp = await telegram_call(settings, "createInvoiceLink", json=body)
    if resp.get("skipped"):
        return ""
    link = resp.get("result")
    if not isinstance(link, str) or not link.strip():
        raise TelegramApiError("Telegram createInvoiceLink returned empty link", response=resp)
    return link.strip()


async def edit_user_star_subscription(
    settings: Settings,
    user_id: int,
    telegram_payment_charge_id: str,
    *,
    is_canceled: bool = True,
) -> dict[str, Any]:
    return await telegram_call(
        settings,
        "editUserStarSubscription",
        json={
            "user_id": user_id,
            "telegram_payment_charge_id": telegram_payment_charge_id,
            "is_canceled": is_canceled,
        },
    )


async def send_photo_file(
    settings: Settings,
    chat_id: int,
    photo_path: Path,
    *,
    caption: str | None = None,
    reply_markup: dict | None = None,
) -> dict[str, Any]:
    data: dict[str, Any] = {"chat_id": str(chat_id)}
    if caption:
        data["caption"] = caption
        data["parse_mode"] = "HTML"
    if reply_markup:
        data["reply_markup"] = json.dumps(reply_markup)
    with photo_path.open("rb") as fh:
        return await telegram_call(
            settings,
            "sendPhoto",
            data=data,
            files={"photo": (photo_path.name, fh, "image/jpeg")},
        )


async def send_photo_media(
    settings: Settings,
    chat_id: int,
    media: str,
    *,
    caption: str | None = None,
    reply_markup: dict | None = None,
) -> dict[str, Any]:
    """media is Telegram file_id or URL."""
    body: dict[str, Any] = {"chat_id": chat_id, "photo": media}
    if caption:
        body["caption"] = caption
        body["parse_mode"] = "HTML"
    if reply_markup:
        body["reply_markup"] = reply_markup
    return await telegram_call(settings, "sendPhoto", json=body)


async def send_media_group(
    settings: Settings,
    chat_id: int,
    media: list[dict[str, Any]],
) -> dict[str, Any]:
    return await telegram_call(
        settings,
        "sendMediaGroup",
        json={"chat_id": chat_id, "media": media},
    )


async def send_photo_album(
    settings: Settings,
    chat_id: int,
    photos: list[str | Path],
    *,
    caption: str | None = None,
) -> dict[str, Any]:
    """Send 2–10 photos as one album. Items are Telegram file_ids/URLs or local paths."""
    return await send_media_album(
        settings, chat_id, [("photo", photo) for photo in photos], caption=caption
    )


async def send_media_album(
    settings: Settings,
    chat_id: int,
    items: list[tuple[str, str | Path]],
    *,
    caption: str | None = None,
    video_meta: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Send 2–10 photos/videos as one album; caption goes on the first item.

    video_meta (width/height/duration) is applied to video items.
    """
    media: list[dict[str, Any]] = []
    local_paths: dict[str, tuple[Path, str]] = {}
    for idx, (kind, source) in enumerate(items):
        if isinstance(source, Path):
            attach_name = f"{kind}{idx}"
            mime = "video/mp4" if kind == "video" else "image/jpeg"
            local_paths[attach_name] = (source, mime)
            item: dict[str, Any] = {"type": kind, "media": f"attach://{attach_name}"}
        else:
            item = {"type": kind, "media": source}
        if kind == "video":
            item["supports_streaming"] = True
            item.update(video_meta or {})
        if idx == 0 and caption:
            item["caption"] = caption
            item["parse_mode"] = "HTML"
        media.append(item)

    if not local_paths:
        return await send_media_group(settings, chat_id, media)

    with ExitStack() as stack:
        files = {
            name: (path.name, stack.enter_context(path.open("rb")), mime)
            for name, (path, mime) in local_paths.items()
        }
        return await telegram_call(
            settings,
            "sendMediaGroup",
            data={"chat_id": str(chat_id), "media": json.dumps(media)},
            files=files,
        )


async def delete_message(
    settings: Settings,
    chat_id: int,
    message_id: int,
) -> dict[str, Any]:
    return await telegram_call(
        settings,
        "deleteMessage",
        json={"chat_id": chat_id, "message_id": message_id},
    )


async def get_chat(settings: Settings, chat_id: int) -> dict[str, Any]:
    return await telegram_call(settings, "getChat", json={"chat_id": chat_id})


async def get_chat_member_count(settings: Settings, chat_id: int) -> int | None:
    """Return channel/supergroup member count, or None on failure."""
    if not chat_id:
        return None
    try:
        payload = await telegram_call(
            settings, "getChatMemberCount", json={"chat_id": chat_id}
        )
        count = payload.get("result")
        return int(count) if count is not None else None
    except Exception:
        logger.exception("getChatMemberCount failed for %s", chat_id)
        return None


async def get_bot_info(settings: Settings) -> dict:
    try:
        payload = await telegram_call(settings, "getMe", json={})
        return payload.get("result") or {}
    except Exception:
        logger.exception("getMe failed")
        return {}


async def get_bot_username(settings: Settings) -> str | None:
    return (await get_bot_info(settings)).get("username")


async def bot_has_main_web_app(settings: Settings) -> bool:
    return bool((await get_bot_info(settings)).get("has_main_web_app"))


async def upload_local_photo(
    settings: Settings,
    chat_id: int,
    photo_path: Path,
) -> str | None:
    """Upload a local photo to Telegram and return file_id (best-effort)."""
    result = await send_photo_file(settings, chat_id, photo_path)
    if result.get("skipped"):
        return None
    photos = result.get("result", {}).get("photo") or []
    if not photos:
        return None
    return photos[-1].get("file_id")
