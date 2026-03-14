"""Tracking and analytics for ARC distributions."""

from __future__ import annotations

from arc_manager.db import (
    DistributionRepository,
    ReviewerRepository,
    get_connection,
)
from arc_manager.models import Distribution, DistributionStatus, Reviewer


def update_reputation_scores(db_path: str) -> int:
    """Recalculate all reviewer reputation scores.

    Score = review_rate * 0.4 + speed_score * 0.3 + consistency * 0.3

    Returns the number of reviewers updated.
    """
    reviewer_repo = ReviewerRepository(db_path)
    dist_repo = DistributionRepository(db_path)
    reviewers = reviewer_repo.list_all()
    updated = 0

    for reviewer in reviewers:
        dists = dist_repo.get_by_reviewer(reviewer.id)
        if not dists:
            continue

        total = len(dists)
        reviewed = [d for d in dists if d.status == DistributionStatus.REVIEWED]
        ghosted = [d for d in dists if d.status == DistributionStatus.GHOSTED]

        # Review rate (0-100)
        review_rate = (len(reviewed) / total * 100) if total > 0 else 0

        # Speed score (0-100): based on avg days to review
        # <7 days = 100, 7-14 = 80, 14-21 = 60, 21-30 = 40, >30 = 20
        if reviewed:
            from datetime import datetime
            total_days = 0
            count = 0
            for d in reviewed:
                if d.sent_date and d.review_date:
                    try:
                        sent = datetime.fromisoformat(d.sent_date)
                        rev = datetime.fromisoformat(d.review_date)
                        total_days += (rev - sent).days
                        count += 1
                    except ValueError:
                        pass
            avg_days = total_days / count if count > 0 else 30
            if avg_days < 7:
                speed_score = 100
            elif avg_days < 14:
                speed_score = 80
            elif avg_days < 21:
                speed_score = 60
            elif avg_days < 30:
                speed_score = 40
            else:
                speed_score = 20
        else:
            speed_score = 0
            avg_days = 0

        # Consistency (0-100): penalize ghosting
        ghost_rate = len(ghosted) / total if total > 0 else 0
        consistency = max(0, (1 - ghost_rate * 2)) * 100

        score = review_rate * 0.4 + speed_score * 0.3 + consistency * 0.3
        score = round(min(100, max(0, score)), 1)

        reviewer_repo.update_reputation(reviewer.id, score)
        reviewer_repo.update_stats(
            reviewer.id,
            total_arcs_sent=total,
            total_reviews_left=len(reviewed),
            avg_days=round(avg_days, 1),
        )
        updated += 1

    return updated


def get_overdue_distributions(db_path: str, days: int = 14) -> list[Distribution]:
    """Find ARC distributions that haven't been reviewed within the threshold."""
    dist_repo = DistributionRepository(db_path)
    return dist_repo.get_overdue(days_threshold=days)


def get_ghosted_reviewers(db_path: str, threshold: int = 2) -> list[Reviewer]:
    """Find reviewers who have ghosted on threshold or more ARCs."""
    reviewer_repo = ReviewerRepository(db_path)
    dist_repo = DistributionRepository(db_path)
    reviewers = reviewer_repo.list_all()
    ghosted = []

    for reviewer in reviewers:
        dists = dist_repo.get_by_reviewer(reviewer.id)
        ghost_count = sum(1 for d in dists if d.status == DistributionStatus.GHOSTED)
        if ghost_count >= threshold:
            ghosted.append(reviewer)

    return ghosted


def suggest_reviewers(db_path: str, book_id: int, count: int = 20) -> list[Reviewer]:
    """Suggest top reviewers by reputation score for a book."""
    reviewer_repo = ReviewerRepository(db_path)
    dist_repo = DistributionRepository(db_path)

    # Get all reviewers sorted by reputation
    all_reviewers = reviewer_repo.list_all()

    # Exclude reviewers who already have this book
    existing = dist_repo.get_by_book(book_id)
    existing_reviewer_ids = {d.reviewer_id for d in existing}

    candidates = [r for r in all_reviewers if r.id not in existing_reviewer_ids]
    return candidates[:count]
