"""Rich console formatters for ARC Manager output."""

from __future__ import annotations

from typing import Dict, Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from arc_manager.models import (
    ARCBook,
    Distribution,
    DistributionStats,
    DistributionStatus,
    Reviewer,
)

console = Console()

STATUS_COLORS = {
    DistributionStatus.PENDING_SEND: "yellow",
    DistributionStatus.SENT: "cyan",
    DistributionStatus.DOWNLOADED: "blue",
    DistributionStatus.REVIEWED: "green",
    DistributionStatus.GHOSTED: "red",
    DistributionStatus.DECLINED: "dim",
}


def display_reviewers(reviewers: list[Reviewer]) -> None:
    """Display a Rich table of reviewers."""
    if not reviewers:
        console.print("[dim]No reviewers found.[/dim]")
        return

    table = Table(title="Reviewers", show_lines=False)
    table.add_column("Name", style="bold")
    table.add_column("Email")
    table.add_column("Platform")
    table.add_column("Score", justify="right")
    table.add_column("Sent", justify="right")
    table.add_column("Reviewed", justify="right")
    table.add_column("Avg Days", justify="right")
    table.add_column("Tags")

    for r in reviewers:
        score_color = "green" if r.reputation_score >= 70 else "yellow" if r.reputation_score >= 40 else "red"
        table.add_row(
            r.name,
            r.email,
            r.platform.value,
            f"[{score_color}]{r.reputation_score:.0f}[/{score_color}]",
            str(r.total_arcs_sent),
            str(r.total_reviews_left),
            f"{r.avg_days_to_review:.0f}" if r.avg_days_to_review else "-",
            ", ".join(r.tags) if r.tags else "-",
        )

    console.print(table)


def display_distributions(distributions: list[Distribution],
                          reviewers: dict[int, Reviewer] | None = None,
                          book: ARCBook | None = None) -> None:
    """Display a Rich table of distributions."""
    if not distributions:
        console.print("[dim]No distributions found.[/dim]")
        return

    title = f"Distributions: {book.title}" if book else "Distributions"
    table = Table(title=title, show_lines=False)
    table.add_column("Reviewer")
    table.add_column("Sent")
    table.add_column("Status")
    table.add_column("Downloaded")
    table.add_column("Reviewed")
    table.add_column("Rating", justify="right")
    table.add_column("Reminders", justify="right")
    table.add_column("Watermark")

    for d in distributions:
        color = STATUS_COLORS.get(d.status, "white")
        reviewer_name = reviewers[d.reviewer_id].name if reviewers and d.reviewer_id in reviewers else str(d.reviewer_id)
        table.add_row(
            reviewer_name,
            d.sent_date[:10] if d.sent_date else "-",
            f"[{color}]{d.status.value}[/{color}]",
            d.download_date[:10] if d.download_date else "-",
            d.review_date[:10] if d.review_date else "-",
            f"{d.review_rating:.1f}" if d.review_rating else "-",
            str(d.reminder_count),
            d.watermark_id[:8] if d.watermark_id else "-",
        )

    console.print(table)


def display_stats(stats: DistributionStats, title: str = "ARC Statistics") -> None:
    """Display a Rich panel with distribution statistics."""
    content = f"""[bold]Total Sent:[/bold] {stats.total_sent}
[bold]Downloaded:[/bold] {stats.total_downloaded}
[bold]Reviewed:[/bold] [green]{stats.total_reviewed}[/green]
[bold]Ghosted:[/bold] [red]{stats.total_ghosted}[/red]
[bold]Review Rate:[/bold] {stats.review_rate_pct:.1f}%
[bold]Avg Days to Review:[/bold] {stats.avg_days_to_review:.1f}"""

    console.print(Panel(content, title=title, border_style="blue"))


def display_overdue(distributions: list[Distribution],
                    reviewers: dict[int, Reviewer] | None = None) -> None:
    """Display a Rich table of overdue ARC distributions."""
    if not distributions:
        console.print("[green]No overdue distributions.[/green]")
        return

    table = Table(title="Overdue ARCs", show_lines=False, border_style="red")
    table.add_column("Reviewer", style="bold")
    table.add_column("Sent")
    table.add_column("Status")
    table.add_column("Reminders", justify="right")
    table.add_column("Last Reminder")

    for d in distributions:
        reviewer_name = reviewers[d.reviewer_id].name if reviewers and d.reviewer_id in reviewers else str(d.reviewer_id)
        table.add_row(
            reviewer_name,
            d.sent_date[:10] if d.sent_date else "-",
            d.status.value,
            str(d.reminder_count),
            d.last_reminder_date[:10] if d.last_reminder_date else "Never",
        )

    console.print(table)
