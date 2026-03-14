"""Tests for data models."""

from arc_manager.models import (
    ARCBook,
    Distribution,
    DistributionStats,
    DistributionStatus,
    Platform,
    Reviewer,
)


def test_reviewer_creation():
    r = Reviewer(id=None, name="Test", email="test@test.com", platform=Platform.AMAZON)
    assert r.name == "Test"
    assert r.email == "test@test.com"
    assert r.platform == Platform.AMAZON
    assert r.reputation_score == 50.0
    assert r.total_arcs_sent == 0
    assert r.tags == []


def test_reviewer_with_tags():
    r = Reviewer(id=None, name="Test", email="test@test.com",
                 platform=Platform.GOODREADS, tags=["sci-fi", "fast-reader"])
    assert r.tags == ["sci-fi", "fast-reader"]


def test_arcbook_creation():
    b = ARCBook(id=None, title="Test Book", author="Author")
    assert b.title == "Test Book"
    assert b.author == "Author"
    assert b.asin is None
    assert b.epub_path == ""


def test_arcbook_with_all_fields():
    b = ARCBook(id=1, title="Test", author="A", epub_path="/tmp/b.epub",
                release_date="2026-01-01", genre="thriller", asin="B0TEST")
    assert b.asin == "B0TEST"
    assert b.genre == "thriller"


def test_distribution_defaults():
    d = Distribution(id=None, book_id=1, reviewer_id=1, watermark_id="ABC123")
    assert d.status == DistributionStatus.PENDING_SEND
    assert d.reminder_count == 0
    assert d.review_url is None
    assert d.review_rating is None


def test_distribution_status_enum():
    assert DistributionStatus.SENT.value == "sent"
    assert DistributionStatus.GHOSTED.value == "ghosted"
    assert DistributionStatus.REVIEWED.value == "reviewed"


def test_platform_enum():
    assert Platform.AMAZON.value == "amazon"
    assert Platform.TIKTOK.value == "tiktok"
    assert Platform.BOOKBUB.value == "bookbub"


def test_distribution_stats():
    s = DistributionStats(total_sent=100, total_reviewed=60,
                          total_ghosted=10, review_rate_pct=60.0)
    assert s.total_sent == 100
    assert s.review_rate_pct == 60.0
