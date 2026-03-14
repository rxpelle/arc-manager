"""Tests for Rich formatters."""

from io import StringIO

from rich.console import Console

from arc_manager.formatters import (
    display_distributions,
    display_overdue,
    display_reviewers,
    display_stats,
)
from arc_manager.models import (
    Distribution,
    DistributionStats,
    DistributionStatus,
    Platform,
    Reviewer,
)


def _capture_output(func, *args, **kwargs):
    """Capture Rich console output."""
    buf = StringIO()
    console = Console(file=buf, force_terminal=True, width=120)
    # Monkey-patch the module console
    import arc_manager.formatters as fmt
    orig = fmt.console
    fmt.console = console
    try:
        func(*args, **kwargs)
    finally:
        fmt.console = orig
    return buf.getvalue()


def test_display_reviewers():
    reviewers = [
        Reviewer(id=1, name="Jane", email="jane@test.com",
                 platform=Platform.AMAZON, reputation_score=85,
                 total_arcs_sent=5, total_reviews_left=4, tags=["thriller"]),
    ]
    output = _capture_output(display_reviewers, reviewers)
    assert "Jane" in output
    assert "jane@test.com" in output
    assert "85" in output


def test_display_reviewers_empty():
    output = _capture_output(display_reviewers, [])
    assert "No reviewers" in output


def test_display_distributions():
    dists = [
        Distribution(id=1, book_id=1, reviewer_id=1,
                     sent_date="2026-03-01T00:00:00",
                     status=DistributionStatus.SENT,
                     watermark_id="ABC123DEF456"),
    ]
    reviewers = {1: Reviewer(id=1, name="Jane", email="j@t.com",
                             platform=Platform.AMAZON)}
    output = _capture_output(display_distributions, dists, reviewers=reviewers)
    assert "Jane" in output
    assert "2026-03-01" in output


def test_display_stats():
    stats = DistributionStats(
        total_sent=50, total_downloaded=40, total_reviewed=30,
        total_ghosted=5, avg_days_to_review=8.5, review_rate_pct=60.0,
    )
    output = _capture_output(display_stats, stats)
    assert "50" in output
    assert "30" in output
    assert "60.0" in output


def test_display_overdue():
    dists = [
        Distribution(id=1, book_id=1, reviewer_id=1,
                     sent_date="2026-01-01T00:00:00",
                     status=DistributionStatus.SENT,
                     reminder_count=2,
                     last_reminder_date="2026-02-01T00:00:00",
                     watermark_id="ABC"),
    ]
    output = _capture_output(display_overdue, dists)
    assert "2026-01-01" in output


def test_display_overdue_empty():
    output = _capture_output(display_overdue, [])
    assert "No overdue" in output
