"""Rome-day quota counters for catalog views, likes, new chats."""

from __future__ import annotations

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import UserDailyUsage

ROME = ZoneInfo("Europe/Rome")


def rome_today() -> date:
    return datetime.now(timezone.utc).astimezone(ROME).date()


async def get_or_create_usage(session: AsyncSession, user_id: int, day: date | None = None) -> UserDailyUsage:
    day = day or rome_today()
    result = await session.execute(
        select(UserDailyUsage).where(UserDailyUsage.user_id == user_id, UserDailyUsage.usage_date == day)
    )
    row = result.scalar_one_or_none()
    if row is not None:
        return row
    row = UserDailyUsage(user_id=user_id, usage_date=day)
    session.add(row)
    await session.flush()
    return row


async def remaining(session: AsyncSession, user_id: int, *, used_field: str, limit: int) -> int:
    if limit <= 0:
        return 0
    row = await get_or_create_usage(session, user_id)
    used = int(getattr(row, used_field, 0) or 0)
    return max(0, limit - used)


async def consume(
    session: AsyncSession,
    user_id: int,
    *,
    used_field: str,
    limit: int,
    amount: int = 1,
) -> tuple[bool, int]:
    """Try to consume quota. Returns (ok, remaining_after)."""
    if amount <= 0:
        row = await get_or_create_usage(session, user_id)
        used = int(getattr(row, used_field, 0) or 0)
        return True, max(0, limit - used)
    row = await get_or_create_usage(session, user_id)
    used = int(getattr(row, used_field, 0) or 0)
    if used + amount > limit:
        return False, max(0, limit - used)
    setattr(row, used_field, used + amount)
    session.add(row)
    return True, max(0, limit - used - amount)
