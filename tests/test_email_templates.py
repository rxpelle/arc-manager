"""Tests for email templates."""

from arc_manager.email_templates import (
    arc_offer_email,
    download_reminder_email,
    review_reminder_email,
    thank_you_email,
)
from arc_manager.models import (
    ARCBook,
    Distribution,
    DistributionStatus,
    Platform,
    Reviewer,
)


def _make_reviewer():
    return Reviewer(id=1, name="Jane Smith", email="jane@test.com",
                    platform=Platform.AMAZON)


def _make_book():
    return ARCBook(id=1, title="The First Key", author="Randy Pellegrini",
                   release_date="2026-06-01", genre="thriller", asin="B0TEST")


def _make_dist():
    return Distribution(id=1, book_id=1, reviewer_id=1,
                        sent_date="2026-03-01T00:00:00",
                        status=DistributionStatus.SENT,
                        watermark_id="ABC123")


def test_arc_offer_email():
    subject, body = arc_offer_email(_make_reviewer(), _make_book())
    assert "The First Key" in subject
    assert "Jane Smith" in body or "Jane" in body
    assert "Randy Pellegrini" in body
    assert "Amazon" in body


def test_download_reminder_email():
    subject, body = download_reminder_email(_make_reviewer(), _make_book(), _make_dist())
    assert "First Key" in subject
    assert "Jane" in body
    assert "2026-03-01" in body


def test_review_reminder_email():
    subject, body = review_reminder_email(_make_reviewer(), _make_book(), _make_dist())
    assert "First Key" in subject
    assert "Jane" in body
    assert "B0TEST" in body


def test_review_reminder_no_asin():
    book = _make_book()
    book.asin = None
    subject, body = review_reminder_email(_make_reviewer(), book, _make_dist())
    assert "ASIN" not in body


def test_thank_you_email():
    dist = _make_dist()
    dist.review_rating = 5.0
    subject, body = thank_you_email(_make_reviewer(), _make_book(), dist)
    assert "Thank" in subject
    assert "5" in body


def test_thank_you_no_rating():
    subject, body = thank_you_email(_make_reviewer(), _make_book(), _make_dist())
    assert "Thank" in subject
