#!/usr/bin/env python3
"""Fill the DB with rich demo data for local QA (Artur + Polina + NPC crowd).

Usage (from repo root):
  cd backend && PYTHONPATH=. ../.venv/bin/python scripts/seed_demo.py
"""

from __future__ import annotations

import asyncio
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.database import async_session_factory  # noqa: E402
from app.models import (  # noqa: E402
    ChatMessage,
    Like,
    MessageRequest,
    MessageRequestStatus,
    Profile,
    ProfilePhoto,
    ProfileStatus,
    Subscription,
    SubscriptionStatus,
    User,
    VerificationStatus,
)

ARTUR_TG = 1039942647
POLINA_TG = 655360545
SEED_MARKER = "demo_seed_v1"

FEMALE_NAMES = [
    "Анна", "Мария", "София", "Елена", "Ирина", "Дарья", "Ксения", "Ольга",
    "Виктория", "Полина", "Алина", "Юлия", "Наталья", "Екатерина", "Валерия",
    "Giulia", "Sofia", "Chiara", "Francesca", "Martina", "Alessia", "Valentina",
    "Elena", "Laura", "Sara", "Greta", "Noemi", "Beatrice", "Camilla", "Elisa",
]
MALE_NAMES = [
    "Александр", "Дмитрий", "Максим", "Иван", "Артём", "Никита", "Сергей", "Андрей",
    "Кирилл", "Роман", "Павел", "Егор", "Игорь", "Владимир", "Михаил",
    "Marco", "Luca", "Andrea", "Matteo", "Alessandro", "Francesco", "Lorenzo",
    "Davide", "Simone", "Riccardo", "Giovanni", "Tommaso", "Nicola", "Fabio", "Paolo",
]
CITIES_RU = ["Милан", "Рим", "Болонья", "Флоренция", "Турин", "Неаполь", "Верона", "Падуя", "Бергамо", "Генуя"]
CITIES_IT = ["Milano", "Roma", "Bologna", "Firenze", "Torino", "Napoli", "Verona", "Padova", "Bergamo", "Genova"]
PROFESSIONS = [
    "дизайнер", "маркетолог", "фотограф", "архитектор", "врач", "преподаватель",
    "предприниматель", "разработчик", "юрист", "бариста", "музыкант", "стилист",
]
HOBBIES = [
    "йога, путешествия", "вино и кухня", "бег, фото", "кино, джаз", "горы, хайкинг",
    "чтение, театр", "велосипед", "танцы", "серфинг", "музеи и кофе",
]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def photo_pool() -> list[str]:
    media = ROOT / "media" / "profiles"
    files = sorted(p.name for p in media.glob("*.jpg"))
    if not files:
        raise SystemExit(f"No photos in {media}")
    return files


async def upsert_tester(
    session,
    *,
    telegram_id: int,
    username: str,
    first_name: str,
    language: str,
    gender: str,
    name: str,
    age: int,
    city: str,
    country: str,
    photos: list[str],
    about: str,
) -> tuple[User, Profile]:
    user = (
        await session.execute(select(User).where(User.telegram_id == telegram_id))
    ).scalar_one_or_none()
    if user is None:
        user = User(telegram_id=telegram_id)
        session.add(user)
        await session.flush()

    user.telegram_username = username
    user.telegram_first_name = first_name
    user.language_code = language
    user.gender = gender
    user.stated_name = name
    user.stated_age = age
    user.gift_credits_granted = True
    user.gift_credits_left = 2
    user.bot_write_access = True
    user.last_seen_at = utcnow()
    user.referral_code = user.referral_code or f"demo{telegram_id % 100000}"

    profile = (
        await session.execute(
            select(Profile).where(Profile.user_id == user.id).options(selectinload(Profile.photos))
        )
    ).scalar_one_or_none()
    if profile is None:
        profile = Profile(user_id=user.id)
        session.add(profile)
        await session.flush()

    now = utcnow()
    profile.name = name
    profile.age = age
    profile.gender = gender
    profile.height_cm = 168 if gender == "female" else 182
    profile.country = country
    profile.city = city
    profile.profession = "продукт" if telegram_id == ARTUR_TG else "маркетинг"
    profile.hobbies = "путешествия, кофе, дизайн"
    profile.about = about
    profile.desired_partner = "Ищу тёплое общение и общие планы"
    profile.telegram_username = username
    profile.personal_data_agreement = True
    profile.status = ProfileStatus.PUBLISHED.value
    profile.approved_at = now - timedelta(days=20)
    profile.paid_at = now - timedelta(days=18)
    profile.published_at = now - timedelta(days=15)
    profile.verification_status = VerificationStatus.VERIFIED.value
    profile.verified_at = now - timedelta(days=10)
    profile.top_until = now + timedelta(days=5)
    profile.cover_question_id = 1
    profile.cover_answer = "Люблю Италию и новые знакомства"
    profile.moderation_feedback = SEED_MARKER

    # Replace photos (avoid lazy-load during flush)
    await session.execute(delete(ProfilePhoto).where(ProfilePhoto.profile_id == profile.id))
    for i, fname in enumerate(photos[:3]):
        session.add(
            ProfilePhoto(
                profile_id=profile.id,
                file_id=f"local:{fname}",
                file_unique_id=f"demo-{telegram_id}-{i}",
                position=i,
            )
        )
    await session.flush()

    # Active Plus
    existing_sub = (
        await session.execute(
            select(Subscription)
            .where(Subscription.user_id == user.id)
            .order_by(Subscription.id.desc())
        )
    ).scalars().first()
    if existing_sub is None:
        existing_sub = Subscription(user_id=user.id, started_at=now - timedelta(days=5), expires_at=now)
        session.add(existing_sub)
    existing_sub.status = SubscriptionStatus.ACTIVE.value
    existing_sub.started_at = now - timedelta(days=5)
    existing_sub.expires_at = now + timedelta(days=25)
    existing_sub.canceled_at = None
    user.last_unlimited_until = existing_sub.expires_at

    await session.flush()
    return user, profile


async def make_npc(
    session,
    *,
    idx: int,
    gender: str,
    photos: list[str],
    with_plus: bool = True,
) -> tuple[User, Profile]:
    tg = 9_000_000_000 + idx
    existing = (
        await session.execute(select(User).where(User.telegram_id == tg))
    ).scalar_one_or_none()
    if existing:
        profile = (
            await session.execute(
                select(Profile).where(Profile.user_id == existing.id).options(selectinload(Profile.photos))
            )
        ).scalar_one_or_none()
        if profile:
            lang = "it" if idx % 3 == 0 else "ru"
            other_lang = "ru" if lang == "it" else "it"
            if not profile.city_translated:
                profile.translated_language = other_lang
                profile.city_translated = (CITIES_RU if lang == "it" else CITIES_IT)[idx % len(CITIES_RU)]
                profile.country_translated = "Италия" if lang == "it" else "Italia"
                session.add(profile)
            return existing, profile

    names = FEMALE_NAMES if gender == "female" else MALE_NAMES
    name = names[idx % len(names)]
    lang = "it" if idx % 3 == 0 else "ru"
    other_lang = "ru" if lang == "it" else "it"
    city = (CITIES_IT if lang == "it" else CITIES_RU)[idx % len(CITIES_RU)]
    city_tr = (CITIES_RU if lang == "it" else CITIES_IT)[idx % len(CITIES_RU)]
    country = "Italia" if lang == "it" else "Италия"
    country_tr = "Италия" if lang == "it" else "Italia"
    now = utcnow()
    user = User(
        telegram_id=tg,
        telegram_username=f"demo_{gender[0]}{idx}",
        telegram_first_name=name,
        language_code=lang,
        gender=gender,
        stated_name=name,
        stated_age=22 + (idx % 18),
        gift_credits_granted=True,
        gift_credits_left=1 if idx % 4 == 0 else 0,
        bot_write_access=True,
        last_seen_at=now - timedelta(hours=idx % 48),
        referral_code=f"npc{idx:03d}",
    )
    session.add(user)
    await session.flush()

    days_ago = idx % 40
    profile = Profile(
        user_id=user.id,
        name=name,
        age=22 + (idx % 18),
        gender=gender,
        height_cm=160 + (idx % 25),
        country=country,
        city=city,
        translated_language=other_lang,
        city_translated=city_tr,
        country_translated=country_tr,
        profession=PROFESSIONS[idx % len(PROFESSIONS)],
        hobbies=HOBBIES[idx % len(HOBBIES)],
        about=f"{name} из {city}. {SEED_MARKER}. Люблю жизнь в Италии и честные знакомства.",
        desired_partner="Ищу человека с чувством юмора и планами на будущее",
        telegram_username=user.telegram_username,
        personal_data_agreement=True,
        status=ProfileStatus.PUBLISHED.value,
        approved_at=now - timedelta(days=days_ago + 2),
        paid_at=now - timedelta(days=days_ago + 1),
        published_at=now - timedelta(days=days_ago),
        verification_status=(
            VerificationStatus.VERIFIED.value if idx % 5 == 0 else VerificationStatus.NONE.value
        ),
        verified_at=now - timedelta(days=3) if idx % 5 == 0 else None,
        top_until=now + timedelta(days=2) if idx % 7 == 0 else None,
        cover_question_id=(idx % 9) + 1,
        cover_answer="Мечтаю о лете у моря",
        moderation_feedback=SEED_MARKER,
    )
    session.add(profile)
    await session.flush()

    for pos in range(min(2, len(photos))):
        fname = photos[(idx + pos) % len(photos)]
        session.add(
            ProfilePhoto(
                profile_id=profile.id,
                file_id=f"local:{fname}",
                file_unique_id=f"npc-{idx}-{pos}-{uuid.uuid4().hex[:8]}",
                position=pos,
            )
        )

    if with_plus:
        session.add(
            Subscription(
                user_id=user.id,
                status=SubscriptionStatus.ACTIVE.value,
                started_at=now - timedelta(days=10),
                expires_at=now + timedelta(days=20),
            )
        )
        user.last_unlimited_until = now + timedelta(days=20)
    await session.flush()
    return user, profile


def _pair(text: str, translated: str | None = None) -> tuple[str, str]:
    """Original + other-language text so Перевод/Оригинал is testable in demo."""
    other = (translated or text).strip()
    return text.strip(), other


async def ensure_thread(
    session,
    *,
    sender: User,
    recipient_profile: Profile,
    status: str,
    letter: str,
    letter_tr: str | None = None,
    reply: str | None = None,
    reply_tr: str | None = None,
    messages: list[tuple[int, str] | tuple[int, str, str]] | None = None,
    hours_ago: int = 2,
) -> MessageRequest:
    letter_src, letter_dst = _pair(letter, letter_tr)
    reply_src, reply_dst = _pair(reply, reply_tr) if reply else (None, None)

    existing = (
        await session.execute(
            select(MessageRequest).where(
                MessageRequest.sender_user_id == sender.id,
                MessageRequest.profile_id == recipient_profile.id,
            )
        )
    ).scalar_one_or_none()
    if existing:
        # Patch older seeds where translation == original (toggle looked broken).
        if existing.text_translated == existing.text and letter_dst != letter_src:
            existing.text = letter_src
            existing.text_translated = letter_dst
        if reply_src and existing.reply_text and existing.reply_text_translated == existing.reply_text:
            if reply_dst and reply_dst != reply_src:
                existing.reply_text = reply_src
                existing.reply_text_translated = reply_dst
        if messages:
            rows = (
                await session.execute(
                    select(ChatMessage)
                    .where(ChatMessage.message_request_id == existing.id)
                    .order_by(ChatMessage.id.asc())
                )
            ).scalars().all()
            for row, spec in zip(rows, messages):
                if len(spec) == 3:
                    _uid, src, dst = spec
                else:
                    _uid, src = spec
                    dst = src
                if row.text_translated == row.text and dst != src:
                    row.text = src
                    row.text_translated = dst
                    session.add(row)
        session.add(existing)
        await session.flush()
        return existing

    now = utcnow()
    created = now - timedelta(hours=hours_ago)
    mr = MessageRequest(
        profile_id=recipient_profile.id,
        sender_user_id=sender.id,
        profile_owner_user_id=recipient_profile.user_id,
        profile_name_snapshot=recipient_profile.name,
        text=letter_src,
        text_translated=letter_dst,
        reply_text=reply_src,
        reply_text_translated=reply_dst,
        sender_name=sender.stated_name or sender.telegram_first_name,
        sender_age=sender.stated_age,
        status=status,
        paid_at_send=True,
        unlocked_at=created + timedelta(minutes=30) if status in {
            MessageRequestStatus.UNLOCKED.value,
            MessageRequestStatus.CHATTING.value,
            MessageRequestStatus.REPLIED.value,
        } else None,
        responded_at=created + timedelta(minutes=20) if reply else None,
        created_at=created,
    )
    # created_at is server_default — set explicitly after flush via SQL if needed
    session.add(mr)
    await session.flush()

    if messages:
        for i, spec in enumerate(messages):
            if len(spec) == 3:
                uid, text, translated = spec
            else:
                uid, text = spec
                translated = text
            src, dst = _pair(text, translated)
            session.add(
                ChatMessage(
                    message_request_id=mr.id,
                    sender_user_id=uid,
                    text=src,
                    text_translated=dst,
                    created_at=created + timedelta(minutes=30 + i * 12),
                )
            )
    await session.flush()
    return mr


async def ensure_like(session, from_user: User, profile: Profile, *, matched: bool = False) -> None:
    existing = (
        await session.execute(
            select(Like).where(Like.from_user_id == from_user.id, Like.profile_id == profile.id)
        )
    ).scalar_one_or_none()
    if existing:
        return
    session.add(
        Like(
            from_user_id=from_user.id,
            profile_id=profile.id,
            matched_at=utcnow() - timedelta(hours=1) if matched else None,
        )
    )


async def main() -> None:
    photos = photo_pool()
    random.seed(42)

    async with async_session_factory() as session:
        artur, artur_p = await upsert_tester(
            session,
            telegram_id=ARTUR_TG,
            username="artur_dreamers",
            first_name="Artur",
            language="ru",
            gender="male",
            name="Артур",
            age=32,
            city="Милан",
            country="Италия",
            photos=photos[:3],
            about="Артур, тестирую Italian Dreamers. Живу в Милане, люблю продукт и хорошие знакомства.",
        )
        polina, polina_p = await upsert_tester(
            session,
            telegram_id=POLINA_TG,
            username="polina_dreamers",
            first_name="Polina",
            language="ru",
            gender="female",
            name="Полина",
            age=29,
            city="Рим",
            country="Италия",
            photos=photos[3:6] if len(photos) >= 6 else photos[:3],
            about="Полина, смотрю продукт Italian Dreamers. Рим, маркетинг, путешествия.",
        )

        females: list[tuple[User, Profile]] = []
        males: list[tuple[User, Profile]] = []
        for i in range(1, 36):
            u, p = await make_npc(session, idx=i, gender="female", photos=photos, with_plus=True)
            females.append((u, p))
        for i in range(36, 71):
            u, p = await make_npc(session, idx=i, gender="male", photos=photos, with_plus=True)
            males.append((u, p))
        # A few without Plus — not in catalog (for realism), still useful as letter senders
        guests: list[tuple[User, Profile]] = []
        for i in range(71, 78):
            u, p = await make_npc(session, idx=i, gender="female" if i % 2 else "male", photos=photos, with_plus=False)
            guests.append((u, p))

        # Artur ↔ Polina active chat (RU originals + IT translations for toggle QA)
        await ensure_thread(
            session,
            sender=artur,
            recipient_profile=polina_p,
            status=MessageRequestStatus.CHATTING.value,
            letter="Полина, привет! Давай сверим экраны Plus и каталог на живых данных.",
            letter_tr="Polina, ciao! Controlliamo le schermate Plus e il catalogo sui dati reali.",
            reply="Привет! Да, смотрю — напиши, что проверить первым.",
            reply_tr="Ciao! Sì, sto guardando — dimmi cosa controllare per prima.",
            messages=[
                (
                    artur.id,
                    "Полина, привет! Давай сверим экраны Plus и каталог на живых данных.",
                    "Polina, ciao! Controlliamo le schermate Plus e il catalogo sui dati reali.",
                ),
                (
                    polina.id,
                    "Привет! Да, смотрю — напиши, что проверить первым.",
                    "Ciao! Sì, sto guardando — dimmi cosa controllare per prima.",
                ),
                (
                    artur.id,
                    "Каталог, чаты, лайки и экран подписки. Я накидал демо-профили.",
                    "Catalogo, chat, like e schermata abbonamento. Ho creato profili demo.",
                ),
                (
                    polina.id,
                    "Ок, захожу в «Участники» и «Сообщения».",
                    "Ok, entro in «Partecipanti» e «Messaggi».",
                ),
                (
                    artur.id,
                    "Если что-то режет глаз по текстам IT — кидай скрин.",
                    "Se qualcosa nei testi IT non va — mandami uno screenshot.",
                ),
            ],
            hours_ago=5,
        )
        # Polina → Artur second thread style pending from NPC side handled below

        # Active chats for Artur with women
        for i, (u, p) in enumerate(females[:6]):
            await ensure_thread(
                session,
                sender=artur,
                recipient_profile=p,
                status=MessageRequestStatus.CHATTING.value,
                letter=f"Привет, {p.name}! Понравилась твоя анкета — как тебе Милан зимой?",
                letter_tr=f"Ciao {p.name}! Mi è piaciuto il tuo profilo — com'è Milano in inverno?",
                reply=f"Привет, Артур! Спасибо 🙂 В {p.city} сейчас уютно, а ты откуда?",
                reply_tr=f"Ciao Artur! Grazie 🙂 A {p.city} ora è accogliente, e tu di dove sei?",
                messages=[
                    (
                        artur.id,
                        f"Привет, {p.name}! Понравилась твоя анкета — как тебе Милан зимой?",
                        f"Ciao {p.name}! Mi è piaciuto il tuo profilo — com'è Milano in inverno?",
                    ),
                    (
                        u.id,
                        f"Привет, Артур! Спасибо 🙂 В {p.city} сейчас уютно, а ты откуда?",
                        f"Ciao Artur! Grazie 🙂 A {p.city} ora è accogliente, e tu di dove sei?",
                    ),
                    (
                        artur.id,
                        "Я в Милане. Может, кофе на выходных?",
                        "Sono a Milano. Magari un caffè nel weekend?",
                    ),
                ],
                hours_ago=8 + i,
            )

        # Pending incoming to Artur (blur/lock content if Plus off — still visible with Plus)
        for i, (u, p) in enumerate(females[6:12]):
            await ensure_thread(
                session,
                sender=u,
                recipient_profile=artur_p,
                status=MessageRequestStatus.PENDING.value,
                letter=f"Артур, привет! Я {p.name} из {p.city}. Увидела анкету — давай познакомимся?",
                letter_tr=f"Artur, ciao! Sono {p.name} di {p.city}. Ho visto il profilo — facciamo conoscenza?",
                hours_ago=1 + i,
            )

        # Waiting outgoing from Artur
        for i, (u, p) in enumerate(females[12:16]):
            await ensure_thread(
                session,
                sender=artur,
                recipient_profile=p,
                status=MessageRequestStatus.PENDING.value,
                letter=f"Привет, {p.name}! Написал из Dreamers — расскажи, что любишь в Италии?",
                letter_tr=f"Ciao {p.name}! Scrivo da Dreamers — cosa ti piace dell'Italia?",
                hours_ago=12 + i,
            )

        # Polina chats with men
        for i, (u, p) in enumerate(males[:6]):
            await ensure_thread(
                session,
                sender=polina,
                recipient_profile=p,
                status=MessageRequestStatus.CHATTING.value,
                letter=f"Ciao {p.name}! Мне откликнулась твоя анкета. Как твой день?",
                letter_tr=f"Ciao {p.name}! Il tuo profilo mi ha colpito. Com'è la tua giornata?",
                reply=f"Ciao Polina! Рад знакомству. День хороший, работаю из {p.city}.",
                reply_tr=f"Ciao Polina! Piacere. Giornata buona, lavoro da {p.city}.",
                messages=[
                    (
                        polina.id,
                        f"Ciao {p.name}! Мне откликнулась твоя анкета. Как твой день?",
                        f"Ciao {p.name}! Il tuo profilo mi ha colpito. Com'è la tua giornata?",
                    ),
                    (
                        u.id,
                        f"Ciao Polina! Рад знакомству. День хороший, работаю из {p.city}.",
                        f"Ciao Polina! Piacere. Giornata buona, lavoro da {p.city}.",
                    ),
                    (
                        polina.id,
                        "Класс. А чем занимаешься, кроме работы?",
                        "Ottimo. E cosa fai oltre al lavoro?",
                    ),
                ],
                hours_ago=6 + i,
            )

        for i, (u, p) in enumerate(males[6:12]):
            await ensure_thread(
                session,
                sender=u,
                recipient_profile=polina_p,
                status=MessageRequestStatus.PENDING.value,
                letter=f"Полина, привет! Я {p.name}. Хочется живого общения — напиши, если интересно.",
                letter_tr=f"Polina, ciao! Sono {p.name}. Vorrei una chat vera — scrivi se ti interessa.",
                hours_ago=2 + i,
            )

        for i, (u, p) in enumerate(males[12:16]):
            await ensure_thread(
                session,
                sender=polina,
                recipient_profile=p,
                status=MessageRequestStatus.PENDING.value,
                letter=f"Привет, {p.name}! Понравился твой профиль — чем увлекаешься?",
                letter_tr=f"Ciao {p.name}! Mi è piaciuto il tuo profilo — quali sono i tuoi hobby?",
                hours_ago=10 + i,
            )

        # Likes both ways + matches
        for u, p in females[:10]:
            await ensure_like(session, artur, p, matched=False)
        for u, p in females[10:15]:
            await ensure_like(session, u, artur_p, matched=False)
        for u, p in females[15:18]:
            await ensure_like(session, artur, p, matched=True)
            await ensure_like(session, u, artur_p, matched=True)

        for u, p in males[:10]:
            await ensure_like(session, polina, p, matched=False)
        for u, p in males[10:15]:
            await ensure_like(session, u, polina_p, matched=False)
        for u, p in males[15:18]:
            await ensure_like(session, polina, p, matched=True)
            await ensure_like(session, u, polina_p, matched=True)

        # Cross like Artur ↔ Polina
        await ensure_like(session, artur, polina_p, matched=True)
        await ensure_like(session, polina, artur_p, matched=True)

        await session.commit()
        print(
            f"OK: Artur={artur.id}, Polina={polina.id}, "
            f"NPC females={len(females)}, males={len(males)}, guests={len(guests)}, photos={len(photos)}"
        )


if __name__ == "__main__":
    asyncio.run(main())
