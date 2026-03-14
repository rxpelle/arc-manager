"""Tests for tracker/analytics module."""

from datetime import datetime, timedelta

from arc_manager.db import (
    BookRepository,
    DistributionRepository,
    ReviewerRepository,
)
from arc_manager.models import (
    ARCBook,
    Distribution,
    DistributionStatus,
    Platform,
    Reviewer,
)
from arc_manager.tracker import (
    get_ghosted_reviewers,
    get_overdue_distributions,
    suggest_reviewers,
    update_reputation_scores,
)
from arc_manager.watermark import generate_watermark_id


def _setup_reviewer_with_dists(db_path, name, email, statuses, days_to_review=None):
    """Helper: create a reviewer with distributions at given statuses."""
    reviewer_repo = ReviewerRepository(db_path)
    book_repo = BookRepository(db_path)
    dist_repo = DistributionRepository(db_path)

    rev = reviewer_repo.add(Reviewer(id=None, name=name, email=email,
                                     platform=Platform.AMAZON))

    # Ensure we have a book
    book = book_repo.find_by_title("Test Book")
    if not book:
        book = book_repo.add(ARCBook(id=None, title="Test Book", author="Auth"))

    for i, status in enumerate(statuses):
        sent = datetime.now() - timedelta(days=60)
        review_date = None
        if status == DistributionStatus.REVIEWED and days_to_review:
            review_date = (sent + timedelta(days=days_to_review)).isoformat()

        dist = Distribution(
            id=None, book_id=book.id, reviewer_id=rev.id,
            sent_date=sent.isoformat(),
            review_date=review_date,
            status=status,
            watermark_id=generate_watermark_id(),
        )
        dist_repo.add(dist)

    return rev


def test_update_reputation_scores(db_path):
    # Good reviewer: all reviewed, fast
    _setup_reviewer_with_dists(
        db_path, "Good", "good@test.com",
        [DistributionStatus.REVIEWED] * 3,
        days_to_review=5,
    )
    # Bad reviewer: all ghosted
    _setup_reviewer_with_dists(
        db_path, "Bad", "bad@test.com",
        [DistributionStatus.GHOSTED] * 3,
    )

    count = update_reputation_scores(db_path)
    assert count == 2

    reviewer_repo = ReviewerRepository(db_path)
    good = reviewer_repo.find_by_email("good@test.com")
    bad = reviewer_repo.find_by_email("bad@test.com")

    assert good.reputation_score > bad.reputation_score
    assert good.reputation_score > 70
    assert bad.reputation_score < 30


def test_get_overdue_distributions(db_path):
    reviewer_repo = ReviewerRepository(db_path)
    book_repo = BookRepository(db_path)
    dist_repo = DistributionRepository(db_path)

    rev = reviewer_repo.add(Reviewer(id=None, name="Rev", email="rev@test.com",
                                     platform=Platform.AMAZON))
    book = book_repo.add(ARCBook(id=None, title="Test", author="Auth"))

    # Old distribution (overdue)
    dist_repo.add(Distribution(
        id=None, book_id=book.id, reviewer_id=rev.id,
        sent_date=(datetime.now() - timedelta(days=20)).isoformat(),
        status=DistributionStatus.SENT,
        watermark_id=generate_watermark_id(),
    ))

    # Recent distribution (not overdue)
    dist_repo.add(Distribution(
        id=None, book_id=book.id, reviewer_id=rev.id,
        sent_date=datetime.now().isoformat(),
        status=DistributionStatus.SENT,
        watermark_id=generate_watermark_id(),
    ))

    overdue = get_overdue_distributions(db_path, days=14)
    assert len(overdue) == 1


def test_get_ghosted_reviewers(db_path):
    _setup_reviewer_with_dists(
        db_path, "Ghost", "ghost@test.com",
        [DistributionStatus.GHOSTED, DistributionStatus.GHOSTED],
    )
    _setup_reviewer_with_dists(
        db_path, "Okay", "okay@test.com",
        [DistributionStatus.REVIEWED, DistributionStatus.GHOSTED],
        days_to_review=10,
    )

    ghosted = get_ghosted_reviewers(db_path, threshold=2)
    assert len(ghosted) == 1
    assert ghosted[0].email == "ghost@test.com"


def test_suggest_reviewers(db_path):
    reviewer_repo = ReviewerRepository(db_path)
    book_repo = BookRepository(db_path)
    dist_repo = DistributionRepository(db_path)

    book = book_repo.add(ARCBook(id=None, title="New Book", author="Auth"))

    for i in range(5):
        reviewer_repo.add(Reviewer(
            id=None, name=f"Rev {i}", email=f"rev{i}@test.com",
            platform=Platform.AMAZON, reputation_score=90 - i * 10,
        ))

    # Send to first reviewer already
    rev0 = reviewer_repo.find_by_email("rev0@test.com")
    dist_repo.add(Distribution(
        id=None, book_id=book.id, reviewer_id=rev0.id,
        status=DistributionStatus.SENT, watermark_id=generate_watermark_id(),
    ))

    suggestions = suggest_reviewers(db_path, book.id, count=3)
    assert len(suggestions) == 3
    # Should not include rev0
    emails = [s.email for s in suggestions]
    assert "rev0@test.com" not in emails
