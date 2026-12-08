"""Strip @handles, links and phones from channel comments before bot repost."""

from __future__ import annotations

import re

from app.services.anti_contact import _PHONE_RE, _URL_RE, _USERNAME_RE

_MULTI_SPACE = re.compile(r"\s{2,}")


def sanitize_comment_text(text: str) -> str:
    value = (text or "").strip()
    if not value:
        return ""
    value = _URL_RE.sub("", value)
    value = _USERNAME_RE.sub("", value)
    value = _PHONE_RE.sub("", value)
    value = _MULTI_SPACE.sub(" ", value).strip(" ,.;:-")
    return value
