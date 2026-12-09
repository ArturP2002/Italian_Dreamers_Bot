"""ORM models: legacy entities + Phase 0 monetization / moderation extensions."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    JSON,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class LanguageCode(StrEnum):
    RU = "ru"
    IT = "it"


class Gender(StrEnum):
    MALE = "male"
    FEMALE = "female"


class WantsChildren(StrEnum):
    YES = "yes"
    NO = "no"
    UNSURE = "unsure"


class MaritalStatus(StrEnum):
    SINGLE = "single"
    DIVORCED = "divorced"


class PublicationOption(StrEnum):
    STANDARD = "standard"
    PRIORITY = "priority"


class ProfileStatus(StrEnum):
    DRAFT = "draft"
    NEW = "new"  # submitted for moderation
    APPROVED = "approved"
    AWAITING_PAYMENT = "awaiting_payment"
    QUEUED = "queued"  # paid, waiting for scheduled_at
    PUBLISHED = "published"
    HIDDEN = "hidden"  # rejected / taken down
    REJECTED = "rejected"


class MessageRequestStatus(StrEnum):
    PENDING = "pending"
    REPLIED = "replied"
    UNLOCKED = "unlocked"
    CHATTING = "chatting"
    REJECTED = "rejected"
    # Recipient profile was taken down and deleted before the chat was opened.
    CLOSED = "closed"
    # No reply within the timeout: credit refunded, conversation closed until a late reply.
    EXPIRED = "expired"
    # legacy alias kept for compatibility
    ACCEPTED = "accepted"


class PaymentProduct(StrEnum):
    MESSAGE_CREDIT = "message_credit"
    MESSAGE_PACK_10 = "message_pack_10"
    PROFILE_PUBLISH = "profile_publish"
    AD_SLOT = "ad_slot"
    UNLIMITED_SUB = "unlimited_sub"
    CATALOG_TOP = "catalog_top"


class PaymentProvider(StrEnum):
    STARS = "stars"
    YOOKASSA = "yookassa"


class PaymentCurrency(StrEnum):
    XTR = "XTR"
    RUB = "RUB"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class LedgerEntryType(StrEnum):
    PURCHASE = "purchase"
    SPEND = "spend"
    ADMIN_GRANT = "admin_grant"
    REFUND = "refund"
    REFERRAL = "referral"


class AdRequestStatus(StrEnum):
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    AWAITING_PAYMENT = "awaiting_payment"
    QUEUED = "queued"
    ACTIVE = "active"
    EXPIRED = "expired"
    REJECTED = "rejected"


class ComplaintStatus(StrEnum):
    OPEN = "open"
    REVIEWED = "reviewed"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class VerificationStatus(StrEnum):
    NONE = "none"
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class SubscriptionStatus(StrEnum):
    ACTIVE = "active"
    CANCELED = "canceled"
    EXPIRED = "expired"


class LegacyAnketaStatus(StrEnum):
    PENDING = "pending"
    INVITED = "invited"
    ACTIVATED = "activated"
    SKIPPED = "skipped"


class CommentDecision(StrEnum):
    KEEP = "keep"
    DELETE = "delete"
    SKIP = "skip"
    FALSE_POSITIVE = "false_positive"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    telegram_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    telegram_first_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    telegram_last_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    language_code: Mapped[str] = mapped_column(String(2), nullable=False, default=LanguageCode.RU.value)
    gender: Mapped[str | None] = mapped_column(String(16), nullable=True)
    stated_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stated_name: Mapped[str | None] = mapped_column(String(20), nullable=True)
    stated_photo_file_id: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    stated_photo_file_unique_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    message_credits: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    gift_credits_granted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    gift_credits_left: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    first_message_free_used: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    registration_bonus_granted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_blocked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    soft_ban_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    telegram_platform: Mapped[str | None] = mapped_column(String(32), nullable=True)
    bot_write_access: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    bot_write_access_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    username_nudge_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    username_nudge_2_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    referral_code: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True)
    referred_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    # True after referrer already received +N top days for this user's Plus purchase.
    referral_plus_rewarded: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    credits_cut_notified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    comment_reply_notify: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    # Last known Plus expiry (kept after subscription ends so UI can show "expired").
    last_unlimited_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )

    profile: Mapped[Profile | None] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )
    payments: Mapped[list[Payment]] = relationship(back_populates="user")
    ledger_entries: Mapped[list[CreditLedgerEntry]] = relationship(back_populates="user")
    complaints_filed: Mapped[list[Complaint]] = relationship(
        back_populates="reporter",
        foreign_keys="Complaint.reporter_user_id",
    )


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    age: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    age_min: Mapped[int] = mapped_column(Integer, nullable=False, default=18)
    age_max: Mapped[int] = mapped_column(Integer, nullable=False, default=99)
    height_cm: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    has_children: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    gender: Mapped[str | None] = mapped_column(String(16), nullable=True)
    wants_children: Mapped[str] = mapped_column(String(16), nullable=False, default=WantsChildren.UNSURE.value)
    marital_status: Mapped[str] = mapped_column(String(32), nullable=False, default=MaritalStatus.SINGLE.value)
    country: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    city: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    profession: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    hobbies: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    about: Mapped[str] = mapped_column(Text, nullable=False, default="")
    desired_partner: Mapped[str] = mapped_column(Text, nullable=False, default="")
    telegram_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    personal_data_agreement: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    publication_option: Mapped[str] = mapped_column(
        String(32),
        default=PublicationOption.STANDARD.value,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(32), default=ProfileStatus.DRAFT.value, nullable=False)

    # Channel splash (Unical_Post): 1 of 9 questions + answer ≤70
    cover_question_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cover_answer: Mapped[str | None] = mapped_column(String(70), nullable=True)
    # Optional greeting video, sent first in the channel album ("local:<file>")
    greeting_video_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    moderation_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Set after successful /broadcast_moderation so the same waiting profile is not messaged twice.
    moderation_waiting_notified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    channel_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    splash_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    # Every channel message of the publication (splash, album items, Write post) for take-down.
    channel_post_message_ids: Mapped[list[int] | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    hidden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    unpaid_reminded_3d_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    unpaid_reminded_14d_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    unpaid_reminded_27d_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=VerificationStatus.NONE.value, server_default="none"
    )
    verification_photo_file_id: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    verification_auto_decision: Mapped[str | None] = mapped_column(String(16), nullable=True)
    verification_auto_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    verification_auto_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    top_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    newcomers_collage_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    newcomers_batch_date: Mapped[str | None] = mapped_column(String(16), nullable=True)

    name_translated: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city_translated: Mapped[str | None] = mapped_column(String(255), nullable=True)
    country_translated: Mapped[str | None] = mapped_column(String(255), nullable=True)
    profession_translated: Mapped[str | None] = mapped_column(Text, nullable=True)
    about_translated: Mapped[str | None] = mapped_column(Text, nullable=True)
    desired_partner_translated: Mapped[str | None] = mapped_column(Text, nullable=True)
    cover_answer_translated: Mapped[str | None] = mapped_column(String(70), nullable=True)
    translated_language: Mapped[str | None] = mapped_column(String(2), nullable=True)
    translated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="profile")
    photos: Mapped[list[ProfilePhoto]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ProfilePhoto.position",
    )
    # Letters outlive a deleted profile (FK is SET NULL) so the other side keeps the chat history.
    message_requests: Mapped[list[MessageRequest]] = relationship(
        back_populates="profile",
        passive_deletes=True,
    )
    publication_slots: Mapped[list[PublicationSlot]] = relationship(
        back_populates="profile",
        passive_deletes=True,
    )


class ProfilePhoto(Base):
    __tablename__ = "profile_photos"
    __table_args__ = (UniqueConstraint("profile_id", "position", name="uq_profile_photos_profile_position"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False)
    file_id: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_unique_id: Mapped[str] = mapped_column(String(255), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    profile: Mapped[Profile] = relationship(back_populates="photos")


class PublicationSlot(Base):
    """One of 10 daily channel slots (Rome date). gender is the quota, occupant may differ."""

    __tablename__ = "publication_slots"
    __table_args__ = (
        UniqueConstraint("slot_date", "slot_index", name="uq_publication_slots_date_index"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slot_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    slot_index: Mapped[int] = mapped_column(Integer, nullable=False)
    time_local: Mapped[str] = mapped_column(String(5), nullable=False)
    gender: Mapped[str] = mapped_column(String(16), nullable=False)
    profile_id: Mapped[int | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    profile: Mapped[Profile | None] = relationship(back_populates="publication_slots")


class MessageRequest(Base):
    __tablename__ = "message_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    sender_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Set when the recipient profile is taken down and deleted.
    profile_name_snapshot: Mapped[str | None] = mapped_column(String(255), nullable=True)
    profile_owner_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    profile_deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    text_translated: Mapped[str | None] = mapped_column(Text, nullable=True)
    reply_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    reply_text_translated: Mapped[str | None] = mapped_column(Text, nullable=True)
    sender_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    sender_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sender_photo_file_id: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default=MessageRequestStatus.PENDING.value, nullable=False, index=True
    )
    unlocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Plain int to avoid circular FK with payments.related_message_request_id
    charged_payment_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # True when send spent a credit or used Dreamers Plus (hold model).
    paid_at_send: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    # Refundable credits held while waiting for a first reply (1 after paid send, 0 after refund/consume).
    credit_held: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    hidden_by_sender: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    hidden_by_recipient: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    sender_telegram_shared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recipient_telegram_shared_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    unlock_from_gift: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    # Cleared from nav/home badge after the participant opens the letter or chat.
    recipient_viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sender_viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    profile: Mapped[Profile | None] = relationship(back_populates="message_requests")
    sender: Mapped[User] = relationship(foreign_keys=[sender_user_id])
    chat_messages: Mapped[list[ChatMessage]] = relationship(
        back_populates="message_request",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    message_request_id: Mapped[int] = mapped_column(
        ForeignKey("message_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sender_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    text_translated: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    message_request: Mapped[MessageRequest] = relationship(back_populates="chat_messages")
    sender: Mapped[User] = relationship()


class ProfileTakedown(Base):
    """Journal of profiles taken down from the channel; the profile itself is deleted."""

    __tablename__ = "profile_takedowns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(Integer, nullable=False)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    telegram_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    telegram_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    age: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    gender: Mapped[str | None] = mapped_column(String(16), nullable=True)
    city: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    country: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    admin_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    deleted_messages: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_messages: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    closed_letters: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    open_chats: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    user_notified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    admin: Mapped[User | None] = relationship(foreign_keys=[admin_user_id])


class ProfileDeletionReason(Base):
    """Exit survey answer recorded when a user deletes their own profile."""

    __tablename__ = "profile_deletion_reasons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    profile_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=PaymentStatus.PENDING.value, nullable=False, index=True)
    provider: Mapped[str] = mapped_column(
        String(32), nullable=False, default=PaymentProvider.STARS.value, server_default="stars"
    )
    currency: Mapped[str] = mapped_column(
        String(8), nullable=False, default=PaymentCurrency.XTR.value, server_default="XTR"
    )
    amount: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    stars_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    provider_payment_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    telegram_payment_charge_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    telegram_payload: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    related_profile_id: Mapped[int | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True
    )
    related_message_request_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    related_ad_request_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="payments")


class CreditLedgerEntry(Base):
    __tablename__ = "credit_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    entry_type: Mapped[str] = mapped_column(String(32), nullable=False)
    delta: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    payment_id: Mapped[int | None] = mapped_column(ForeignKey("payments.id", ondelete="SET NULL"), nullable=True)
    message_request_id: Mapped[int | None] = mapped_column(
        ForeignKey("message_requests.id", ondelete="SET NULL"), nullable=True
    )
    note: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped[User] = relationship(back_populates="ledger_entries")


class AdRequest(Base):
    __tablename__ = "ad_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default=AdRequestStatus.PENDING.value, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="other")
    body: Mapped[str] = mapped_column(Text, nullable=False, default="")
    contact: Mapped[str | None] = mapped_column(String(255), nullable=True)
    desired_date: Mapped[str | None] = mapped_column(String(64), nullable=True)
    media_file_id: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    moderation_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    channel_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    reminded_7d_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reminded_30d_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped[User] = relationship()


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reporter_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reported_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    message_request_id: Mapped[int | None] = mapped_column(
        ForeignKey("message_requests.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=ComplaintStatus.OPEN.value, nullable=False, index=True)
    admin_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    reporter: Mapped[User] = relationship(
        back_populates="complaints_filed",
        foreign_keys=[reporter_user_id],
    )


class Like(Base):
    __tablename__ = "likes"
    __table_args__ = (UniqueConstraint("from_user_id", "profile_id", name="uq_likes_user_profile"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    matched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=SubscriptionStatus.ACTIVE.value, index=True
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    renewal_reminded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    telegram_charge_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payment_id: Mapped[int | None] = mapped_column(ForeignKey("payments.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class GroupComment(Base):
    __tablename__ = "group_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    telegram_user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
    telegram_message_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    decision: Mapped[str] = mapped_column(String(32), nullable=False, default=CommentDecision.KEEP.value, index=True)
    reason: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class GroupStrike(Base):
    __tablename__ = "group_strikes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, unique=True, index=True)
    count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    window_started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    restricted_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class LegacyAnketa(Base):
    __tablename__ = "legacy_anketas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    channel_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    gender: Mapped[str | None] = mapped_column(String(16), nullable=True)
    city: Mapped[str | None] = mapped_column(String(255), nullable=True)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    telegram_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=LegacyAnketaStatus.PENDING.value, index=True
    )
    invite_token: Mapped[str | None] = mapped_column(String(64), nullable=True, unique=True)
    invited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    activated_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class TravelInterest(Base):
    """Users who tapped «notify me» on the coming Travel section."""

    __tablename__ = "travel_interests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, unique=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CatalogProfileView(Base):
    """Tracks which catalog profiles a guest saw on a given Rome day (daily gate)."""

    __tablename__ = "catalog_profile_views"
    __table_args__ = (
        UniqueConstraint("user_id", "profile_id", "view_date", name="uq_catalog_views_user_profile_day"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    profile_id: Mapped[int] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    view_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class AppSetting(Base):
    """Key/value product settings editable from admin (limits, etc.)."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(255), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class UserDailyUsage(Base):
    """Per-Rome-day counters: catalog views, likes, new chats."""

    __tablename__ = "user_daily_usage"
    __table_args__ = (UniqueConstraint("user_id", "usage_date", name="uq_user_daily_usage_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    usage_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    catalog_views: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    likes: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    new_chats: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class CatalogImpression(Base):
    """Lifetime first/last time a viewer saw a catalog profile (for 14-day recycle)."""

    __tablename__ = "catalog_impressions"
    __table_args__ = (UniqueConstraint("user_id", "profile_id", name="uq_catalog_impressions_user_profile"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    profile_id: Mapped[int] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class WaitingTeaserPhoto(Base):
    """Admin-picked 6 photos shown on the post-send waiting screen (by viewer gender)."""

    __tablename__ = "waiting_teaser_photos"
    __table_args__ = (
        UniqueConstraint("audience_gender", "position", name="uq_waiting_teaser_gender_pos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    audience_gender: Mapped[str] = mapped_column(String(16), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    file_id: Mapped[str] = mapped_column(String(1024), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
