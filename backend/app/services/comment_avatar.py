"""Small square avatars for channel comment cards (link-preview / compact photo)."""

from __future__ import annotations

import logging
from io import BytesIO
from pathlib import Path

from PIL import Image

from app.config import Settings
from app.models import Profile
from app.services.telegram_api import download_file_bytes

logger = logging.getLogger(__name__)

MEDIA_ROOT = Path(__file__).resolve().parents[2] / "media"
PROFILES_DIR = MEDIA_ROOT / "profiles"
THUMBS_DIR = MEDIA_ROOT / "comment-thumbs"
THUMB_SIZE = 160


def _cover_crop(img: Image.Image, size: int = THUMB_SIZE) -> Image.Image:
    rgb = img.convert("RGB")
    w, h = rgb.size
    side = min(w, h)
    left = (w - side) // 2
    top = max(0, int((h - side) * 0.18))
    crop = rgb.crop((left, top, left + side, top + side))
    return crop.resize((size, size), Image.Resampling.LANCZOS)


def _local_source(profile: Profile) -> Path | None:
    photos = sorted(profile.photos or [], key=lambda p: p.position)
    if not photos:
        return None
    fid = photos[0].file_id or ""
    if not fid.startswith("local:"):
        return None
    path = PROFILES_DIR / fid.removeprefix("local:")
    return path if path.is_file() else None


def _telegram_file_id(profile: Profile) -> str | None:
    photos = sorted(profile.photos or [], key=lambda p: p.position)
    if not photos:
        return None
    fid = photos[0].file_id or ""
    if not fid or fid.startswith("local:"):
        return None
    return fid


def thumb_path_for(profile_id: int) -> Path:
    THUMBS_DIR.mkdir(parents=True, exist_ok=True)
    return THUMBS_DIR / f"{profile_id}.jpg"


def write_thumb_from_image(profile_id: int, img: Image.Image) -> Path:
    out = thumb_path_for(profile_id)
    _cover_crop(img).save(out, format="JPEG", quality=82, optimize=True)
    return out


def write_thumb_from_bytes(profile_id: int, data: bytes) -> Path | None:
    try:
        img = Image.open(BytesIO(data))
    except OSError:
        logger.exception("Cannot decode comment avatar bytes for profile %s", profile_id)
        return None
    return write_thumb_from_image(profile_id, img)


def write_thumb_from_path(profile_id: int, source: Path) -> Path | None:
    try:
        img = Image.open(source)
    except OSError:
        logger.exception("Cannot open comment avatar %s", source)
        return None
    return write_thumb_from_image(profile_id, img)


async def ensure_comment_thumb(settings: Settings, profile: Profile) -> Path | None:
    """Build/cache a 160×160 JPEG for the profile's first photo."""
    out = thumb_path_for(profile.id)
    local = _local_source(profile)
    if local is not None:
        if out.is_file() and out.stat().st_mtime >= local.stat().st_mtime:
            return out
        return write_thumb_from_path(profile.id, local)

    tg_fid = _telegram_file_id(profile)
    if not tg_fid:
        return out if out.is_file() else None
    if out.is_file() and out.stat().st_size > 0:
        return out
    data = await download_file_bytes(settings, tg_fid)
    if not data:
        return None
    return write_thumb_from_bytes(profile.id, data)


def public_thumb_url(settings: Settings, profile_id: int) -> str | None:
    """HTTPS URL Telegram can fetch for link preview (via WEBAPP_URL → /media proxy)."""
    base = (settings.webapp_url or "").rstrip("/")
    if not base.startswith("https://"):
        return None
    return f"{base}/media/comment-thumbs/{profile_id}.jpg"
