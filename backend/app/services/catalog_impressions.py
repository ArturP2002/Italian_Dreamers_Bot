"""Persistent catalog 'seen' tracking + 14-day recycle eligibility."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CatalogImpression, Like, MessageRequest, Profile
from app.services.catalog import ACTIVE_LETTER_STATUSES


async def impression_map(session: AsyncSession, user_id: int) -> dict[int, CatalogImpression]:
    result = await session.execute(
        select(CatalogImpression).where(CatalogImpression.user_id == user_id)
    )
    return {row.profile_id: row for row in result.scalars().all()}


async def record_impressions(session: AsyncSession, user_id: int, profile_ids: list[int]) -> None:
    if not profile_ids:
        return
    now = datetime.now(timezone.utc)
    existing = await impression_map(session, user_id)
    for pid in profile_ids:
        row = existing.get(pid)
        if row is None:
            session.add(
                CatalogImpression(
                    user_id=user_id,
                    profile_id=pid,
                    first_seen_at=now,
                    last_seen_at=now,
                )
            )
        else:
            row.last_seen_at = now
            session.add(row)
    await session.flush()


async def liked_or_messaged_ids(session: AsyncSession, user_id: int, profile_ids: list[int]) -> set[int]:
    if not profile_ids:
        return set()
    liked = await session.execute(
        select(Like.profile_id).where(Like.from_user_id == user_id, Like.profile_id.in_(profile_ids))
    )
    messaged = await session.execute(
        select(MessageRequest.profile_id).where(
            MessageRequest.sender_user_id == user_id,
            MessageRequest.profile_id.in_(profile_ids),
            MessageRequest.status.in_(list(ACTIVE_LETTER_STATUSES)),
        )
    )
    return {int(x) for x in liked.scalars().all()} | {
        int(x) for x in messaged.scalars().all() if x is not None
    }


def split_for_feed(
    profiles: list[Profile],
    *,
    impressions: dict[int, CatalogImpression],
    engaged_ids: set[int],
    recycle_days: int,
    now: datetime | None = None,
) -> tuple[list[Profile], list[Profile], list[Profile]]:
    """Return (unseen, recyclable, rest)."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=max(1, recycle_days))
    unseen: list[Profile] = []
    recycle: list[Profile] = []
    rest: list[Profile] = []
    for p in profiles:
        imp = impressions.get(p.id)
        if imp is None:
            unseen.append(p)
            continue
        first = imp.first_seen_at
        if first.tzinfo is None:
            first = first.replace(tzinfo=timezone.utc)
        if p.id not in engaged_ids and first <= cutoff:
            recycle.append(p)
        else:
            rest.append(p)
    return unseen, recycle, rest
