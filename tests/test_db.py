"""Tests for database operations."""

import pytest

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
from arc_manager.watermark import generate_watermark_id


# --- Reviewer Repository Tests ---

class TestReviewerRepository:
    def test_add_and_find_by_email(self, reviewer_repo, sample_reviewer):
        added = reviewer_repo.add(sample_reviewer)
        assert added.id is not None
        found = reviewer_repo.find_by_email("jane@example.com")
        assert found is not None
        assert found.name == "Jane Smith"
        assert found.platform == Platform.AMAZON

    def test_find_by_email_not_found(self, reviewer_repo):
        assert reviewer_repo.find_by_email("nobody@test.com") is None

    def test_find_by_name(self, reviewer_repo, sample_reviewer):
        reviewer_repo.add(sample_reviewer)
        results = reviewer_repo.find_by_name("Jane")
        assert len(results) == 1
        assert results[0].name == "Jane Smith"

    def test_list_all(self, reviewer_repo):
        for i in range(3):
            r = Reviewer(id=None, name=f"Rev {i}", email=f"rev{i}@test.com",
                         platform=Platform.AMAZON, reputation_score=50 + i * 10)
            reviewer_repo.add(r)
        all_revs = reviewer_repo.list_all()
        assert len(all_revs) == 3
        # Should be sorted by reputation desc
        assert all_revs[0].reputation_score >= all_revs[1].reputation_score

    def test_update_reputation(self, reviewer_repo, sample_reviewer):
        added = reviewer_repo.add(sample_reviewer)
        reviewer_repo.update_reputation(added.id, 85.5)
        found = reviewer_repo.find_by_email("jane@example.com")
        assert found.reputation_score == 85.5

    def test_delete(self, reviewer_repo, sample_reviewer):
        added = reviewer_repo.add(sample_reviewer)
        reviewer_repo.delete(added.id)
        assert reviewer_repo.find_by_email("jane@example.com") is None

    def test_search(self, reviewer_repo, sample_reviewer):
        sample_reviewer.notes = "writes detailed fantasy reviews"
        reviewer_repo.add(sample_reviewer)
        results = reviewer_repo.search("fantasy")
        assert len(results) == 1

    def test_list_by_tag(self, reviewer_repo, sample_reviewer):
        reviewer_repo.add(sample_reviewer)
        results = reviewer_repo.list_by_tag("thriller-fan")
        assert len(results) == 1

    def test_tags_roundtrip(self, reviewer_repo, sample_reviewer):
        reviewer_repo.add(sample_reviewer)
        found = reviewer_repo.find_by_email("jane@example.com")
        assert "thriller-fan" in found.tags
        assert "top-reviewer" in found.tags

    def test_duplicate_email_raises(self, reviewer_repo, sample_reviewer):
        reviewer_repo.add(sample_reviewer)
        with pytest.raises(Exception):
            reviewer_repo.add(sample_reviewer)


# --- Book Repository Tests ---

class TestBookRepository:
    def test_add_and_find(self, book_repo, sample_book):
        added = book_repo.add(sample_book)
        assert added.id is not None
        found = book_repo.find_by_title("First Key")
        assert found is not None
        assert found.title == "The First Key"

    def test_find_by_title_not_found(self, book_repo):
        assert book_repo.find_by_title("Nonexistent") is None

    def test_list_all(self, book_repo):
        book_repo.add(ARCBook(id=None, title="Book A", author="Auth A",
                              release_date="2026-01-01"))
        book_repo.add(ARCBook(id=None, title="Book B", author="Auth B",
                              release_date="2026-06-01"))
        books = book_repo.list_all()
        assert len(books) == 2

    def test_delete(self, book_repo, sample_book):
        added = book_repo.add(sample_book)
        book_repo.delete(added.id)
        assert book_repo.find_by_title("First Key") is None


# --- Distribution Repository Tests ---

class TestDistributionRepository:
    def test_add_and_get_by_book(self, dist_repo, sample_distribution):
        added = dist_repo.add(sample_distribution)
        assert added.id is not None
        dists = dist_repo.get_by_book(sample_distribution.book_id)
        assert len(dists) == 1
        assert dists[0].status == DistributionStatus.SENT

    def test_get_by_reviewer(self, dist_repo, sample_distribution):
        dist_repo.add(sample_distribution)
        dists = dist_repo.get_by_reviewer(sample_distribution.reviewer_id)
        assert len(dists) == 1

    def test_find_by_book_and_reviewer(self, dist_repo, sample_distribution):
        dist_repo.add(sample_distribution)
        found = dist_repo.find_by_book_and_reviewer(
            sample_distribution.book_id, sample_distribution.reviewer_id
        )
        assert found is not None

    def test_update_status_to_downloaded(self, dist_repo, sample_distribution):
        added = dist_repo.add(sample_distribution)
        dist_repo.update_status(added.id, DistributionStatus.DOWNLOADED)
        dists = dist_repo.get_by_book(sample_distribution.book_id)
        assert dists[0].status == DistributionStatus.DOWNLOADED
        assert dists[0].download_date is not None

    def test_update_status_to_reviewed(self, dist_repo, sample_distribution):
        added = dist_repo.add(sample_distribution)
        dist_repo.update_status(
            added.id, DistributionStatus.REVIEWED,
            review_url="https://amazon.com/review/123",
            review_rating=4.5,
        )
        dists = dist_repo.get_by_book(sample_distribution.book_id)
        assert dists[0].status == DistributionStatus.REVIEWED
        assert dists[0].review_url == "https://amazon.com/review/123"
        assert dists[0].review_rating == 4.5

    def test_get_stats(self, dist_repo, sample_distribution):
        dist_repo.add(sample_distribution)
        stats = dist_repo.get_stats(sample_distribution.book_id)
        assert stats.total_sent == 1
        assert stats.total_reviewed == 0

    def test_get_stats_overall(self, dist_repo, sample_distribution):
        dist_repo.add(sample_distribution)
        stats = dist_repo.get_stats()
        assert stats.total_sent == 1

    def test_increment_reminder(self, dist_repo, sample_distribution):
        added = dist_repo.add(sample_distribution)
        dist_repo.increment_reminder(added.id)
        dists = dist_repo.get_by_book(sample_distribution.book_id)
        assert dists[0].reminder_count == 1
        assert dists[0].last_reminder_date is not None

    def test_get_overdue(self, db_path, book_repo, reviewer_repo, dist_repo):
        book = book_repo.add(ARCBook(id=None, title="Test", author="Auth"))
        rev = reviewer_repo.add(Reviewer(id=None, name="Rev", email="r@t.com",
                                         platform=Platform.AMAZON))
        # Create a distribution with old sent_date
        dist = Distribution(
            id=None, book_id=book.id, reviewer_id=rev.id,
            sent_date="2020-01-01T00:00:00",
            status=DistributionStatus.SENT,
            watermark_id=generate_watermark_id(),
        )
        dist_repo.add(dist)
        overdue = dist_repo.get_overdue(days_threshold=14)
        assert len(overdue) == 1

    def test_mark_ghosted(self, db_path, book_repo, reviewer_repo, dist_repo):
        book = book_repo.add(ARCBook(id=None, title="Test", author="Auth"))
        rev = reviewer_repo.add(Reviewer(id=None, name="Rev", email="r@t.com",
                                         platform=Platform.AMAZON))
        dist = Distribution(
            id=None, book_id=book.id, reviewer_id=rev.id,
            sent_date="2020-01-01T00:00:00",
            status=DistributionStatus.SENT,
            watermark_id=generate_watermark_id(),
        )
        dist_repo.add(dist)
        count = dist_repo.mark_ghosted(days_threshold=30)
        assert count == 1
        dists = dist_repo.get_by_book(book.id)
        assert dists[0].status == DistributionStatus.GHOSTED
