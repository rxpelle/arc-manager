"""Tests for watermark generation."""

from arc_manager.watermark import generate_watermark_id, watermark_text


def test_generate_watermark_id_format():
    wid = generate_watermark_id()
    assert len(wid) == 12
    assert wid.isalnum()
    assert wid == wid.upper()


def test_generate_watermark_id_unique():
    ids = {generate_watermark_id() for _ in range(100)}
    assert len(ids) == 100


def test_watermark_text():
    text = watermark_text("Jane Smith", "ABC123DEF456")
    assert "Jane Smith" in text
    assert "ABC123DEF456" in text
    assert "ARC Copy" in text
