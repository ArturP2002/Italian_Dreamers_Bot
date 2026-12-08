"""Comment avatar thumbs stay small (not full-size portraits)."""

from io import BytesIO
from pathlib import Path

from PIL import Image

from app.services.comment_avatar import THUMB_SIZE, write_thumb_from_image, write_thumb_from_path


def test_write_thumb_is_square_160(tmp_path: Path, monkeypatch) -> None:
    from app.services import comment_avatar as mod

    monkeypatch.setattr(mod, "THUMBS_DIR", tmp_path)

    src = tmp_path / "wide.jpg"
    Image.new("RGB", (1200, 800), (200, 100, 50)).save(src, format="JPEG")

    out = write_thumb_from_path(42, src)
    assert out is not None
    assert out.name == "42.jpg"
    img = Image.open(out)
    assert img.size == (THUMB_SIZE, THUMB_SIZE)


def test_write_thumb_from_image_bytes_roundtrip(tmp_path: Path, monkeypatch) -> None:
    from app.services import comment_avatar as mod

    monkeypatch.setattr(mod, "THUMBS_DIR", tmp_path)
    img = Image.new("RGB", (640, 960), (30, 40, 50))
    out = write_thumb_from_image(7, img)
    buf = BytesIO()
    Image.open(out).save(buf, format="JPEG")
    assert len(buf.getvalue()) < 80_000
