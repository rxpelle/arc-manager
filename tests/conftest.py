"""Shared fixtures for ARC Manager tests."""

import os
import tempfile

import pytest

from arc_manager.db import (
    BookRepository,
    DistributionRepository,
    ReviewerRepository,
    init_db,
)
from arc_manager.models import ARCBook, Distribution, DistributionStatus, Platform, Reviewer
from arc_manager.watermark import generate_watermark_id


@pytest.fixture
def db_path():
    """Create a temporary database."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    init_db(path)
    yield path
    os.unlink(path)


@pytest.fixture
def reviewer_repo(db_path):
    return ReviewerRepository(db_path)


@pytest.fixture
def book_repo(db_path):
    return BookRepository(db_path)


@pytest.fixture
def dist_repo(db_path):
    return DistributionRepository(db_path)


@pytest.fixture
def sample_reviewer():
    return Reviewer(
        id=None,
        name="Jane Smith",
        email="jane@example.com",
        platform=Platform.AMAZON,
        tags=["thriller-fan", "top-reviewer"],
        notes="Great reviewer",
    )


@pytest.fixture
def sample_book():
    return ARCBook(
        id=None,
        title="The First Key",
        author="Randy Pellegrini",
        epub_path="/tmp/book.epub",
        release_date="2026-06-01",
        genre="thriller",
        asin="B0EXAMPLE",
    )


@pytest.fixture
def sample_distribution(sample_book, sample_reviewer, book_repo, reviewer_repo):
    book = book_repo.add(sample_book)
    reviewer = reviewer_repo.add(sample_reviewer)
    return Distribution(
        id=None,
        book_id=book.id,
        reviewer_id=reviewer.id,
        status=DistributionStatus.SENT,
        watermark_id=generate_watermark_id(),
    )
