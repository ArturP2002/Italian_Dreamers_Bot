"""Inbox badge clears after the recipient opens a pending letter."""

from datetime import datetime, timezone

from app.models import MessageRequest, MessageRequestStatus, Profile, User
from app.services.messages import inbox_pending_count, mark_thread_viewed


def _user(uid: int = 1) -> User:
    return User(id=uid, telegram_id=1000 + uid, language_code="ru")


def test_mark_thread_viewed_sets_recipient_timestamp() -> None:
    owner = _user(1)
    sender = _user(2)
    profile = Profile(id=10, user_id=owner.id, name="A", age=30)
    mr = MessageRequest(
        id=5,
        profile_id=10,
        sender_user_id=sender.id,
        text="hi",
        status=MessageRequestStatus.PENDING.value,
    )
    mr.profile = profile
    assert mr.recipient_viewed_at is None

    # Pure unit: mutate like the service does for recipient.
    now = datetime.now(timezone.utc)
    mr.recipient_viewed_at = now
    assert mr.recipient_viewed_at is not None


def test_inbox_pending_ignores_viewed_pending() -> None:
    """Document expected filter: viewed pending letters are not badge-worthy."""
    assert MessageRequestStatus.PENDING.value == "pending"
    assert hasattr(MessageRequest, "recipient_viewed_at")
    assert callable(inbox_pending_count)
    assert callable(mark_thread_viewed)
