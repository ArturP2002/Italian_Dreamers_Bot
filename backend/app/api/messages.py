"""Inbox, letter form, unlock, bilingual chat, credit invoices."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import AuthContext, get_auth_context
from app.config import Settings, get_settings
from app.database import get_session
from app.models import MessageRequest, MessageRequestStatus, Profile, ProfileStatus, User, VerificationStatus
from app.services.messages import (
    MessageServiceError,
    create_message_request,
    get_message_request,
    get_published_profile,
    hide_message_thread,
    inbox_pending_count,
    mark_thread_viewed,
    list_chat_messages,
    list_inbox,
    reject_message_request,
    reply_message_request,
    send_chat_message,
    share_own_telegram,
    unlock_with_credit,
)
from app.services.entitlements import has_unlimited
from app.services.payments import create_credit_payment, send_credit_invoice
from app.services.profiles import get_user_profile
from app.services.referrals import (
    claim_referral,
    count_invited,
    count_plus_invited,
    ensure_referral_code,
    referral_link,
    referral_top_days_for_invites,
)
from app.services.vision import assess_profile_photo

router = APIRouter(tags=["messages"])

MEDIA_ROOT = Path(__file__).resolve().parents[2] / "media" / "letters"
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}


class ChatMessageOut(BaseModel):
    id: int
    sender_user_id: int
    text: str
    text_translated: str | None
    created_at: datetime
    is_mine: bool


class MessageRequestOut(BaseModel):
    id: int
    status: str
    direction: str  # incoming | outgoing
    text: str
    text_translated: str | None
    reply_text: str | None
    reply_text_translated: str | None
    sender_name: str | None
    sender_age: int | None
    sender_photo_url: str | None
    sender_city: str | None = None
    profile_id: int | None
    profile_name: str | None
    profile_age: int | None
    profile_photo_url: str | None
    profile_city: str | None
    profile_about: str | None
    counterpart_profile_id: int | None = None
    counterpart_city: str | None = None
    counterpart_height_cm: int | None = None
    counterpart_verified: bool = False
    common_points: list[str] = Field(default_factory=list)
    counterpart_username: str | None
    counterpart_telegram_link: str | None
    profile_deleted: bool = False
    unlocked_at: datetime | None
    created_at: datetime
    responded_at: datetime | None
    can_reply: bool
    can_reject: bool
    can_unlock: bool
    can_chat: bool
    message_credits: int
    has_unlimited: bool = False
    unlock_from_gift: bool = False
    gift_credits_left: int = 0
    i_shared_telegram: bool = False
    peer_shared_telegram: bool = False
    moved_to_telegram: bool = False
    content_locked: bool = False


class InboxOut(BaseModel):
    items: list[MessageRequestOut]
    pending_incoming: int
    message_credits: int


class SenderIdentityOut(BaseModel):
    source: str  # profile | saved
    name: str
    age: int
    city: str | None
    photo_url: str | None


class WriteTargetOut(BaseModel):
    profile_id: int
    name: str
    age: int
    city: str
    photo_url: str | None
    gender: str | None
    age_min: int
    age_max: int
    verified: bool = False
    sender: SenderIdentityOut | None = None
    recipient_active: bool = True
    anketa_percent: int = 0


class ChatOut(BaseModel):
    request_id: int
    status: str
    messages: list[ChatMessageOut]
    counterpart_name: str | None
    counterpart_age: int | None = None
    counterpart_city: str | None = None
    counterpart_height_cm: int | None = None
    counterpart_verified: bool = False
    counterpart_photo_url: str | None = None
    counterpart_profile_id: int | None = None
    counterpart_telegram_link: str | None
    common_points: list[str] = Field(default_factory=list)
    profile_deleted: bool = False
    can_send: bool
    unlock_from_gift: bool = False
    gift_credits_left: int = 0
    i_shared_telegram: bool = False
    peer_shared_telegram: bool = False
    peer_telegram_link: str | None = None
    can_share_telegram: bool = False


class ReplyIn(BaseModel):
    text: str = Field(min_length=1, max_length=1200)


class ChatSendIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class BuyCreditsIn(BaseModel):
    pack: bool = False
    message_request_id: int | None = None


class ReferralOut(BaseModel):
    code: str
    link: str
    referred_by_user_id: int | None
    invited_count: int = 0
    plus_invited_count: int = 0
    bonus_credits: int = 0
    bonus_top_days: int = 3
    top_days_earned: int = 0


def _photo_url(file_id: str | None) -> str | None:
    if not file_id:
        return None
    if file_id.startswith("local:"):
        rel = file_id.removeprefix("local:")
        if rel.startswith("letters/"):
            return f"/media/{rel}"
        return f"/media/profiles/{rel}"
    return None


APPROVED_PROFILE_STATUSES = {
    ProfileStatus.APPROVED.value,
    ProfileStatus.AWAITING_PAYMENT.value,
    ProfileStatus.QUEUED.value,
    ProfileStatus.PUBLISHED.value,
}
STATED_NAME_MAX = 20


@dataclass
class _SenderIdentity:
    source: str
    name: str
    age: int
    city: str | None
    photo_file_id: str | None


async def _resolve_sender_identity(session: AsyncSession, user: User) -> _SenderIdentity | None:
    profile = await get_user_profile(session, user.id)
    if profile is not None and profile.status in APPROVED_PROFILE_STATUSES:
        photos = sorted(profile.photos or [], key=lambda p: p.position)
        return _SenderIdentity(
            source="profile",
            name=profile.name,
            age=profile.age,
            city=profile.city,
            photo_file_id=photos[0].file_id if photos else None,
        )
    if user.stated_name and user.stated_age:
        return _SenderIdentity(
            source="saved",
            name=user.stated_name,
            age=user.stated_age,
            city=None,
            photo_file_id=user.stated_photo_file_id,
        )
    return None


def _tg_link(username: str | None) -> str | None:
    if not username:
        return None
    clean = username.strip().lstrip("@")
    return f"https://t.me/{clean}" if clean else None


def _raise_service(exc: MessageServiceError) -> None:
    mapping = {
        "blocked": status.HTTP_403_FORBIDDEN,
        "soft_banned": status.HTTP_403_FORBIDDEN,
        "forbidden": status.HTTP_403_FORBIDDEN,
        "self": status.HTTP_400_BAD_REQUEST,
        "no_username": status.HTTP_400_BAD_REQUEST,
        "duplicate": status.HTTP_409_CONFLICT,
        "pending_limit": status.HTTP_429_TOO_MANY_REQUESTS,
        "rate_hour": status.HTTP_429_TOO_MANY_REQUESTS,
        "rate_day": status.HTTP_429_TOO_MANY_REQUESTS,
        "photo_required": status.HTTP_400_BAD_REQUEST,
        "photo_not_confirmed": status.HTTP_400_BAD_REQUEST,
        "no_person": status.HTTP_400_BAD_REQUEST,
        "group_photo": status.HTTP_400_BAD_REQUEST,
        "contact_forbidden": status.HTTP_400_BAD_REQUEST,
        "text_short": status.HTTP_400_BAD_REQUEST,
        "text_long": status.HTTP_400_BAD_REQUEST,
        "name_invalid": status.HTTP_400_BAD_REQUEST,
        "age_invalid": status.HTTP_400_BAD_REQUEST,
        "bad_status": status.HTTP_409_CONFLICT,
        "no_credits": status.HTTP_402_PAYMENT_REQUIRED,
        "need_plus": status.HTTP_402_PAYMENT_REQUIRED,
        "locked": status.HTTP_409_CONFLICT,
        "profile_deleted": status.HTTP_409_CONFLICT,
    }
    raise HTTPException(status_code=mapping.get(exc.code, 400), detail={"code": exc.code, "message": exc.message})


_COMMON_STOPWORDS = {
    "и", "в", "на", "с", "по", "для", "или", "не", "но", "из", "от", "до", "за", "к", "о", "об",
    "люблю", "нравится", "очень", "много", "все", "всё", "свои", "свой", "как", "что", "это",
    "e", "in", "di", "da", "con", "per", "che", "non", "una", "uno", "del", "della", "dei", "delle",
    "amo", "molto", "mi", "piace", "fare", "sono", "anche", "tutto", "tutti",
    "and", "the", "for", "with", "love", "like", "very", "much",
}


def _localize_field(original: str | None, translated: str | None, viewer_lang: str) -> str | None:
    lang = (viewer_lang or "ru").lower()
    if lang.startswith("ru"):
        if translated and any("\u0400" <= ch <= "\u04ff" for ch in translated):
            return translated
        return original or translated
    if lang.startswith("it"):
        if translated and not any("\u0400" <= ch <= "\u04ff" for ch in translated):
            return translated
        return original or translated
    return original or translated


def _localize_profile_city(profile: Profile | None, viewer_lang: str) -> str | None:
    if profile is None:
        return None
    return _localize_field(profile.city, profile.city_translated, viewer_lang)


def _hobby_tokens(text: str | None) -> dict[str, str]:
    if not text:
        return {}
    out: dict[str, str] = {}
    for raw in re.split(r"[,;./·•\n]+", text):
        phrase = raw.strip()
        if not phrase:
            continue
        for word in re.findall(r"[A-Za-zА-Яа-яЁёÀ-ÿ]{4,}", phrase):
            key = word.lower()
            if key not in _COMMON_STOPWORDS and key not in out:
                out[key] = word.capitalize()
    return out


def _compute_common_points(
    my_profile: Profile | None,
    peer_profile: Profile | None,
    viewer_lang: str = "ru",
) -> list[str]:
    if my_profile is None or peer_profile is None:
        return []
    is_it = (viewer_lang or "ru").lower().startswith("it")
    points: list[str] = []

    my_cities = {
        c.strip().lower()
        for c in (my_profile.city, my_profile.city_translated)
        if c and c.strip()
    }
    peer_cities = {
        c.strip().lower()
        for c in (peer_profile.city, peer_profile.city_translated)
        if c and c.strip()
    }
    if my_cities and peer_cities and (my_cities & peer_cities):
        city_label = _localize_profile_city(peer_profile, viewer_lang) or peer_profile.city
        points.append(
            f"Stessa città — {city_label}" if is_it else f"Один город — {city_label}"
        )
    else:
        my_countries = {
            c.strip().lower()
            for c in (my_profile.country, my_profile.country_translated)
            if c and c.strip()
        }
        peer_countries = {
            c.strip().lower()
            for c in (peer_profile.country, peer_profile.country_translated)
            if c and c.strip()
        }
        if my_countries and peer_countries and (my_countries & peer_countries):
            country_label = _localize_field(
                peer_profile.country, peer_profile.country_translated, viewer_lang
            ) or peer_profile.country
            points.append(
                f"Stesso paese — {country_label}" if is_it else f"Одна страна — {country_label}"
            )

    my_tokens = _hobby_tokens(my_profile.hobbies)
    my_tokens.update(_hobby_tokens(getattr(my_profile, "hobbies_translated", None)))
    peer_tokens = _hobby_tokens(peer_profile.hobbies)
    peer_tokens.update(_hobby_tokens(getattr(peer_profile, "hobbies_translated", None)))
    shared_keys = [k for k in my_tokens if k in peer_tokens]
    if shared_keys:
        labels = [my_tokens[k] for k in shared_keys[:3]]
        joined = ", ".join(labels)
        points.append(
            f"Interessi in comune: {joined}" if is_it else f"Общие интересы: {joined}"
        )

    if my_profile.wants_children and peer_profile.wants_children:
        if my_profile.wants_children == peer_profile.wants_children == "yes":
            points.append("Entrambi volete figli" if is_it else "Оба хотите детей")
        elif my_profile.wants_children == peer_profile.wants_children == "no":
            points.append("Entrambi non volete figli" if is_it else "Оба не планируете детей")
    if my_profile.has_children and peer_profile.has_children:
        points.append("Entrambi avete figli" if is_it else "У обоих есть дети")

    return points[:4]


def _serialize_request(mr: MessageRequest, viewer: User, *, has_unlimited: bool = False) -> MessageRequestOut:
    profile = mr.profile
    is_incoming = bool(profile and profile.user_id == viewer.id)
    direction = "incoming" if is_incoming else "outgoing"
    viewer_lang = viewer.language_code or "ru"

    profile_photo = None
    if profile and profile.photos:
        first = sorted(profile.photos, key=lambda p: p.position)[0]
        profile_photo = _photo_url(first.file_id)

    sender_prof = mr.sender.profile if mr.sender else None
    sender_photo = _photo_url(mr.sender_photo_file_id)
    if not sender_photo and sender_prof and sender_prof.photos:
        first_sp = sorted(sender_prof.photos, key=lambda p: p.position)[0]
        sender_photo = _photo_url(first_sp.file_id)

    status_val = mr.status
    can_chat = status_val in {
        MessageRequestStatus.UNLOCKED.value,
        MessageRequestStatus.CHATTING.value,
    }
    i_shared = bool(
        mr.recipient_telegram_shared_at if is_incoming else mr.sender_telegram_shared_at
    )
    peer_shared = bool(
        mr.sender_telegram_shared_at if is_incoming else mr.recipient_telegram_shared_at
    )
    counterpart_username = None
    if can_chat and peer_shared:
        if is_incoming:
            counterpart_username = mr.sender.telegram_username if mr.sender else None
        else:
            counterpart_username = (
                (profile.telegram_username if profile else None)
                or (profile.user.telegram_username if profile and profile.user else None)
            )

    # After a late reply the initiator must re-open: hide reply text until unlock.
    reply_text = mr.reply_text
    reply_text_translated = mr.reply_text_translated
    if (
        not is_incoming
        and status_val == MessageRequestStatus.REPLIED.value
        and not can_chat
    ):
        reply_text = None
        reply_text_translated = None

    # No / expired Plus: hide new incoming letter body; open chats stay readable.
    content_locked = False
    letter_text = mr.text
    letter_text_translated = mr.text_translated
    if (
        is_incoming
        and not has_unlimited
        and status_val
        in {
            MessageRequestStatus.PENDING.value,
            MessageRequestStatus.EXPIRED.value,
            MessageRequestStatus.REPLIED.value,
        }
    ):
        content_locked = True
        letter_text = ""
        letter_text_translated = None
        reply_text = None
        reply_text_translated = None

    can_reply = (
        is_incoming
        and has_unlimited
        and status_val
        in {
            MessageRequestStatus.PENDING.value,
            MessageRequestStatus.EXPIRED.value,
        }
    )
    if is_incoming:
        counterpart_profile = sender_prof
        my_profile = profile
        counterpart_profile_id = sender_prof.id if sender_prof else None
    else:
        counterpart_profile = profile
        my_profile = sender_prof
        counterpart_profile_id = mr.profile_id

    sender_city = _localize_profile_city(sender_prof, viewer_lang)
    profile_city = _localize_profile_city(profile, viewer_lang)
    counterpart_city = sender_city if is_incoming else profile_city
    counterpart_height_cm = (
        counterpart_profile.height_cm
        if counterpart_profile and counterpart_profile.height_cm
        else None
    )
    counterpart_verified = bool(
        counterpart_profile
        and counterpart_profile.verification_status == VerificationStatus.VERIFIED.value
    )
    common_points = _compute_common_points(my_profile, counterpart_profile, viewer_lang)

    return MessageRequestOut(
        id=mr.id,
        status=status_val,
        direction=direction,
        text=letter_text,
        text_translated=letter_text_translated,
        reply_text=reply_text,
        reply_text_translated=reply_text_translated,
        sender_name=mr.sender_name,
        sender_age=mr.sender_age,
        sender_photo_url=sender_photo,
        sender_city=sender_city,
        profile_id=mr.profile_id,
        profile_name=profile.name if profile else mr.profile_name_snapshot,
        profile_age=profile.age if profile else None,
        profile_photo_url=profile_photo,
        profile_city=profile_city,
        profile_about=profile.about if profile else None,
        counterpart_profile_id=counterpart_profile_id,
        counterpart_city=counterpart_city,
        counterpart_height_cm=counterpart_height_cm,
        counterpart_verified=counterpart_verified,
        common_points=common_points,
        counterpart_username=counterpart_username,
        counterpart_telegram_link=_tg_link(counterpart_username) if can_chat else None,
        profile_deleted=mr.profile_deleted_at is not None,
        unlocked_at=mr.unlocked_at,
        created_at=mr.created_at,
        responded_at=mr.responded_at,
        can_reply=can_reply,
        can_reject=is_incoming and has_unlimited and status_val == MessageRequestStatus.PENDING.value,
        can_unlock=(
            not is_incoming
            and status_val == MessageRequestStatus.REPLIED.value
        ),
        can_chat=can_chat,
        message_credits=viewer.message_credits,
        has_unlimited=has_unlimited,
        unlock_from_gift=bool(mr.unlock_from_gift),
        gift_credits_left=int(viewer.gift_credits_left or 0),
        i_shared_telegram=i_shared,
        peer_shared_telegram=peer_shared,
        moved_to_telegram=i_shared or peer_shared,
        content_locked=content_locked,
    )


async def _out(session: AsyncSession, mr: MessageRequest, viewer: User) -> MessageRequestOut:
    unlimited = await has_unlimited(session, viewer.id)
    return _serialize_request(mr, viewer, has_unlimited=unlimited)


@router.get("/messages/inbox", response_model=InboxOut)
async def get_inbox(
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
) -> InboxOut:
    items = await list_inbox(session, auth.user)
    visible = []
    for mr in items:
        is_incoming = bool(mr.profile and mr.profile.user_id == auth.user.id)
        if is_incoming and mr.hidden_by_recipient:
            continue
        # Rejected («не интересно») не висят во входящих.
        if is_incoming and mr.status == MessageRequestStatus.REJECTED.value:
            continue
        if not is_incoming and mr.hidden_by_sender:
            continue
        visible.append(mr)
    pending = await inbox_pending_count(session, auth.user)
    unlimited = await has_unlimited(session, auth.user.id)
    return InboxOut(
        items=[_serialize_request(mr, auth.user, has_unlimited=unlimited) for mr in visible],
        pending_incoming=pending,
        message_credits=auth.user.message_credits,
    )


@router.get("/messages/write-target/{profile_id}", response_model=WriteTargetOut)
async def write_target(
    profile_id: int,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
) -> WriteTargetOut:
    profile = await get_published_profile(session, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found or not in catalog")
    photo = None
    if profile.photos:
        first = sorted(profile.photos, key=lambda p: p.position)[0]
        photo = _photo_url(first.file_id)
    identity = await _resolve_sender_identity(session, auth.user)
    from app.models import VerificationStatus
    from app.services.profiles import get_user_profile, profile_completion_percent

    recipient_active = await has_unlimited(session, profile.user_id)
    my_profile = await get_user_profile(session, auth.user.id)

    return WriteTargetOut(
        profile_id=profile.id,
        name=profile.name,
        age=profile.age,
        city=profile.city,
        photo_url=photo,
        gender=profile.gender,
        age_min=profile.age_min or 18,
        age_max=profile.age_max or 99,
        verified=profile.verification_status == VerificationStatus.VERIFIED.value,
        sender=SenderIdentityOut(
            source=identity.source,
            name=identity.name,
            age=identity.age,
            city=identity.city,
            photo_url=_photo_url(identity.photo_file_id),
        )
        if identity
        else None,
        recipient_active=recipient_active,
        anketa_percent=profile_completion_percent(my_profile),
    )


@router.post("/messages", response_model=MessageRequestOut, status_code=201)
async def create_letter(
    profile_id: int = Form(...),
    text: str = Form(...),
    sender_name: str | None = Form(None),
    sender_age: int | None = Form(None),
    photo_is_mine: str = Form("false"),
    photo: UploadFile | None = File(None),
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> MessageRequestOut:
    if auth.user.is_blocked:
        raise HTTPException(status_code=403, detail="Blocked")
    profile = await get_published_profile(session, profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found or not in catalog")

    photo_file_id: str | None = None
    uploaded = False
    photo_confirmed = (photo_is_mine or "").strip().lower() in {"1", "true", "yes", "on"}
    if photo is not None and photo.filename:
        content_type = (photo.content_type or "").lower()
        if content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(status_code=400, detail="Invalid image type")
        raw = await photo.read()
        if len(raw) > 8 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="Image too large")
        if not photo_confirmed:
            raise HTTPException(
                status_code=400,
                detail={"code": "photo_not_confirmed", "message": "Confirm the photo is yours"},
            )
        check = await assess_profile_photo(
            raw,
            mime=content_type if content_type.startswith("image/") else "image/jpeg",
            api_key=settings.translation_api_key,
            model=settings.openai_vision_model,
        )
        if check == "no_person":
            raise HTTPException(
                status_code=400,
                detail={"code": "no_person", "message": "Photo must show a person"},
            )
        if check == "group":
            raise HTTPException(
                status_code=400,
                detail={"code": "group_photo", "message": "Photo must show only one person"},
            )
        ext = "jpg"
        if "png" in content_type:
            ext = "png"
        elif "webp" in content_type:
            ext = "webp"
        name = f"{auth.user.id}_{uuid.uuid4().hex[:12]}.{ext}"
        dest = MEDIA_ROOT / name
        dest.write_bytes(raw)
        photo_file_id = f"local:letters/{name}"
        uploaded = True

    identity = await _resolve_sender_identity(session, auth.user)
    # Prefill from saved identity, but allow edits from the form.
    name_value = (sender_name or "").strip() or (identity.name if identity else "")
    if identity is not None and not uploaded:
        photo_file_id = photo_file_id or identity.photo_file_id
    if not name_value or len(name_value) > STATED_NAME_MAX:
        raise HTTPException(
            status_code=400, detail={"code": "name_invalid", "message": "Invalid sender name"}
        )
    age_value = sender_age if sender_age is not None else (identity.age if identity else None)
    if age_value is None:
        raise HTTPException(
            status_code=400, detail={"code": "age_invalid", "message": "Invalid sender age"}
        )

    if not photo_file_id:
        raise HTTPException(
            status_code=400,
            detail={"code": "photo_required", "message": "Your photo is required"},
        )

    try:
        mr = await create_message_request(
            session,
            settings,
            sender=auth.user,
            profile=profile,
            text=text,
            sender_name=name_value,
            sender_age=age_value,
            sender_photo_file_id=photo_file_id,
            remember_identity=True,
        )
    except MessageServiceError as exc:
        _raise_service(exc)
    return await _out(session, mr, auth.user)


@router.get("/messages/{request_id}", response_model=MessageRequestOut)
async def get_letter(
    request_id: int,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
) -> MessageRequestOut:
    mr = await get_message_request(session, request_id, for_user=auth.user)
    if mr is None:
        raise HTTPException(status_code=404, detail="Not found")
    mr = await mark_thread_viewed(session, mr=mr, actor=auth.user)
    return await _out(session, mr, auth.user)


@router.post("/messages/{request_id}/reject", response_model=MessageRequestOut)
async def reject_letter(
    request_id: int,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> MessageRequestOut:
    mr = await get_message_request(session, request_id, for_user=auth.user)
    if mr is None:
        raise HTTPException(status_code=404, detail="Not found")
    try:
        mr = await reject_message_request(session, settings, mr=mr, actor=auth.user)
    except MessageServiceError as exc:
        _raise_service(exc)
    return await _out(session, mr, auth.user)


@router.post("/messages/{request_id}/reply", response_model=MessageRequestOut)
async def reply_letter(
    request_id: int,
    body: ReplyIn,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> MessageRequestOut:
    mr = await get_message_request(session, request_id, for_user=auth.user)
    if mr is None:
        raise HTTPException(status_code=404, detail="Not found")
    try:
        mr = await reply_message_request(
            session, settings, mr=mr, actor=auth.user, reply_text=body.text
        )
    except MessageServiceError as exc:
        _raise_service(exc)
    return await _out(session, mr, auth.user)


@router.post("/messages/{request_id}/unlock", response_model=MessageRequestOut)
async def unlock_letter(
    request_id: int,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> MessageRequestOut:
    mr = await get_message_request(session, request_id, for_user=auth.user)
    if mr is None:
        raise HTTPException(status_code=404, detail="Not found")
    try:
        mr = await unlock_with_credit(session, settings, mr=mr, actor=auth.user)
    except MessageServiceError as exc:
        _raise_service(exc)
    await session.refresh(auth.user)
    return await _out(session, mr, auth.user)


@router.post("/messages/{request_id}/share-telegram", response_model=MessageRequestOut)
async def share_telegram(
    request_id: int,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> MessageRequestOut:
    mr = await get_message_request(session, request_id, for_user=auth.user)
    if mr is None:
        raise HTTPException(status_code=404, detail="Not found")
    try:
        mr = await share_own_telegram(session, settings, mr=mr, actor=auth.user)
    except MessageServiceError as exc:
        _raise_service(exc)
    return await _out(session, mr, auth.user)


@router.post("/messages/{request_id}/hide", response_model=MessageRequestOut)
async def hide_letter(
    request_id: int,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
) -> MessageRequestOut:
    mr = await get_message_request(session, request_id, for_user=auth.user)
    if mr is None:
        raise HTTPException(status_code=404, detail="Not found")
    try:
        mr = await hide_message_thread(session, mr=mr, actor=auth.user)
    except MessageServiceError as exc:
        _raise_service(exc)
    return await _out(session, mr, auth.user)


@router.post("/messages/buy-credits")
async def buy_credits(
    body: BuyCreditsIn,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    # Plus-only: per-message credits are discontinued.
    raise HTTPException(
        status_code=410,
        detail={"code": "need_plus", "message": "Credits discontinued — Dreamers Plus required"},
    )


@router.get("/messages/{request_id}/chat", response_model=ChatOut)
async def get_chat(
    request_id: int,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
) -> ChatOut:
    mr = await get_message_request(session, request_id, for_user=auth.user)
    if mr is None:
        raise HTTPException(status_code=404, detail="Not found")
    if mr.status not in {
        MessageRequestStatus.UNLOCKED.value,
        MessageRequestStatus.CHATTING.value,
    }:
        raise HTTPException(status_code=409, detail="Chat not unlocked")
    mr = await mark_thread_viewed(session, mr=mr, actor=auth.user)
    msgs = await list_chat_messages(session, mr)
    is_incoming = bool(mr.profile and mr.profile.user_id == auth.user.id)
    i_shared = bool(
        mr.recipient_telegram_shared_at if is_incoming else mr.sender_telegram_shared_at
    )
    peer_shared = bool(
        mr.sender_telegram_shared_at if is_incoming else mr.recipient_telegram_shared_at
    )
    viewer_lang = auth.user.language_code or "ru"
    sender_prof = mr.sender.profile if mr.sender else None
    if sender_prof is None:
        sender_prof = await get_user_profile(session, mr.sender_user_id)

    photo = None
    age = None
    city = None
    if is_incoming:
        counterpart = mr.sender_name
        age = mr.sender_age
        city = _localize_profile_city(sender_prof, viewer_lang)
        photo = _photo_url(mr.sender_photo_file_id)
        if not photo and sender_prof and sender_prof.photos:
            first_sp = sorted(sender_prof.photos, key=lambda p: p.position)[0]
            photo = _photo_url(first_sp.file_id)
        uname = mr.sender.telegram_username if mr.sender else None
        counterpart_profile = sender_prof
        my_profile = mr.profile
        counterpart_profile_id = sender_prof.id if sender_prof else None
    else:
        counterpart = mr.profile.name if mr.profile else mr.profile_name_snapshot
        age = mr.profile.age if mr.profile else None
        city = _localize_profile_city(mr.profile, viewer_lang)
        if mr.profile and mr.profile.photos:
            first = sorted(mr.profile.photos, key=lambda p: p.position)[0]
            photo = _photo_url(first.file_id)
        uname = (
            (mr.profile.telegram_username if mr.profile else None)
            or (mr.profile.user.telegram_username if mr.profile and mr.profile.user else None)
        )
        counterpart_profile = mr.profile
        my_profile = sender_prof
        counterpart_profile_id = mr.profile_id

    peer_link = _tg_link(uname) if peer_shared else None
    counterpart_height_cm = (
        counterpart_profile.height_cm
        if counterpart_profile and counterpart_profile.height_cm
        else None
    )
    counterpart_verified = bool(
        counterpart_profile
        and counterpart_profile.verification_status == VerificationStatus.VERIFIED.value
    )
    common_points = _compute_common_points(my_profile, counterpart_profile, viewer_lang)

    return ChatOut(
        request_id=mr.id,
        status=mr.status,
        messages=[
            ChatMessageOut(
                id=m.id,
                sender_user_id=m.sender_user_id,
                text=m.text,
                text_translated=m.text_translated,
                created_at=m.created_at,
                is_mine=m.sender_user_id == auth.user.id,
            )
            for m in msgs
        ],
        counterpart_name=counterpart,
        counterpart_age=age,
        counterpart_city=city,
        counterpart_height_cm=counterpart_height_cm,
        counterpart_verified=counterpart_verified,
        counterpart_photo_url=photo,
        counterpart_profile_id=counterpart_profile_id,
        counterpart_telegram_link=peer_link,
        common_points=common_points,
        profile_deleted=mr.profile is None,
        can_send=mr.profile is not None,
        unlock_from_gift=bool(mr.unlock_from_gift),
        gift_credits_left=int(auth.user.gift_credits_left or 0),
        i_shared_telegram=i_shared,
        peer_shared_telegram=peer_shared,
        peer_telegram_link=peer_link,
        can_share_telegram=bool((auth.user.telegram_username or "").strip()) and not i_shared,
    )


@router.post("/messages/{request_id}/chat", response_model=ChatMessageOut)
async def post_chat(
    request_id: int,
    body: ChatSendIn,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> ChatMessageOut:
    mr = await get_message_request(session, request_id, for_user=auth.user)
    if mr is None:
        raise HTTPException(status_code=404, detail="Not found")
    try:
        msg = await send_chat_message(
            session, settings, mr=mr, actor=auth.user, text=body.text
        )
    except MessageServiceError as exc:
        _raise_service(exc)
    return ChatMessageOut(
        id=msg.id,
        sender_user_id=msg.sender_user_id,
        text=msg.text,
        text_translated=msg.text_translated,
        created_at=msg.created_at,
        is_mine=True,
    )


@router.get("/me/referral", response_model=ReferralOut)
async def get_referral(
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> ReferralOut:
    return await _referral_out(session, settings, auth.user)


async def _referral_out(session: AsyncSession, settings: Settings, user: User) -> ReferralOut:
    code = ensure_referral_code(user)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    invited = await count_invited(session, user)
    plus_invited = await count_plus_invited(session, user)
    top_days = max(0, settings.referral_bonus_top_days)
    return ReferralOut(
        code=code,
        link=await referral_link(settings, code),
        referred_by_user_id=user.referred_by_user_id,
        invited_count=invited,
        plus_invited_count=plus_invited,
        bonus_credits=0,
        bonus_top_days=top_days,
        top_days_earned=referral_top_days_for_invites(settings, plus_invited),
    )


class ClaimReferralIn(BaseModel):
    code: str = Field(min_length=1, max_length=32)


@router.post("/me/referral/claim", response_model=ReferralOut)
async def claim_referral(
    body: ClaimReferralIn,
    auth: AuthContext = Depends(get_auth_context),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> ReferralOut:
    await claim_referral(session, settings, user=auth.user, code=body.code)
    return await _referral_out(session, settings, auth.user)
