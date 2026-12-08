"""Admin-tunable product limits (guest/Plus quotas, catalog recycle)."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppSetting

# Defaults match Polina's final TZ (all overridable in admin).
DEFAULTS: dict[str, str] = {
    "guest_daily_views": "20",
    "plus_daily_views": "60",
    "plus_daily_likes": "30",
    "plus_daily_new_chats": "10",
    "gift_conversations": "3",
    "catalog_recycle_days": "14",
}


@dataclass(frozen=True)
class ProductLimits:
    guest_daily_views: int = 20
    plus_daily_views: int = 60
    plus_daily_likes: int = 30
    plus_daily_new_chats: int = 10
    gift_conversations: int = 3
    catalog_recycle_days: int = 14

    def as_public_dict(self) -> dict[str, int]:
        return asdict(self)


async def _load_raw(session: AsyncSession) -> dict[str, str]:
    result = await session.execute(select(AppSetting))
    return {row.key: row.value for row in result.scalars().all()}


def _parse_int(raw: dict[str, str], key: str, fallback: int) -> int:
    try:
        return max(0, int(raw.get(key, DEFAULTS[key])))
    except (TypeError, ValueError):
        return fallback


async def get_product_limits(session: AsyncSession) -> ProductLimits:
    raw = await _load_raw(session)
    return ProductLimits(
        guest_daily_views=_parse_int(raw, "guest_daily_views", 20),
        plus_daily_views=_parse_int(raw, "plus_daily_views", 60),
        plus_daily_likes=_parse_int(raw, "plus_daily_likes", 30),
        plus_daily_new_chats=_parse_int(raw, "plus_daily_new_chats", 10),
        gift_conversations=_parse_int(raw, "gift_conversations", 3),
        catalog_recycle_days=_parse_int(raw, "catalog_recycle_days", 14),
    )


async def set_product_limits(session: AsyncSession, updates: dict[str, int]) -> ProductLimits:
    allowed = set(DEFAULTS)
    raw = await _load_raw(session)
    for key, value in updates.items():
        if key not in allowed:
            continue
        raw[key] = str(max(0, int(value)))
        existing = await session.get(AppSetting, key)
        if existing is None:
            session.add(AppSetting(key=key, value=raw[key]))
        else:
            existing.value = raw[key]
            session.add(existing)
    await session.commit()
    return await get_product_limits(session)


async def get_setting(session: AsyncSession, key: str, default: str = "") -> str:
    row = await session.get(AppSetting, key)
    return row.value if row else default


async def set_setting(session: AsyncSession, key: str, value: str) -> None:
    row = await session.get(AppSetting, key)
    if row is None:
        session.add(AppSetting(key=key, value=value))
    else:
        row.value = value
        session.add(row)
