"""CLI interface for ARC Manager."""

import csv
import sys

import click
from rich.console import Console

from arc_manager.config import get_config
from arc_manager.db import (
    BookRepository,
    DistributionRepository,
    ReviewerRepository,
    init_db,
)
from arc_manager.email_templates import (
    arc_offer_email,
    download_reminder_email,
    review_reminder_email,
    thank_you_email,
)
from arc_manager.formatters import (
    display_distributions,
    display_overdue,
    display_reviewers,
    display_stats,
)
from arc_manager.models import (
    ARCBook,
    Distribution,
    DistributionStatus,
    Platform,
    Reviewer,
)
from arc_manager.tracker import update_reputation_scores
from arc_manager.watermark import generate_watermark_id

console = Console()


def get_db_path(ctx: click.Context) -> str:
    """Get database path from context."""
    return ctx.obj["db_path"]


@click.group()
@click.option("--db", default="", help="Database path (default: ~/.arc-manager/arcs.db)")
@click.pass_context
def cli(ctx, db):
    """ARC Manager - Manage Advance Reader Copy distribution."""
    ctx.ensure_object(dict)
    config = get_config(db_path=db)
    ctx.obj["db_path"] = config.db_path
    init_db(config.db_path)


@cli.command("add-reviewer")
@click.argument("name")
@click.argument("email")
@click.option("--platform", "-p", type=click.Choice([p.value for p in Platform]),
              default="amazon", help="Review platform")
@click.option("--tags", "-t", default="", help="Comma-separated tags")
@click.option("--notes", "-n", default="", help="Notes about this reviewer")
@click.pass_context
def add_reviewer(ctx, name, email, platform, tags, notes):
    """Add a new reviewer."""
    db_path = get_db_path(ctx)
    repo = ReviewerRepository(db_path)

    existing = repo.find_by_email(email)
    if existing:
        console.print(f"[red]Reviewer with email {email} already exists.[/red]")
        return

    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    reviewer = Reviewer(
        id=None,
        name=name,
        email=email,
        platform=Platform(platform),
        tags=tag_list,
        notes=notes,
    )
    repo.add(reviewer)
    console.print(f"[green]Added reviewer: {name} ({email})[/green]")


@cli.command("import-reviewers")
@click.argument("csv_file", type=click.Path(exists=True))
@click.pass_context
def import_reviewers(ctx, csv_file):
    """Bulk import reviewers from a CSV file.

    CSV columns: name, email, platform, tags, notes
    """
    db_path = get_db_path(ctx)
    repo = ReviewerRepository(db_path)
    added = 0
    skipped = 0

    with open(csv_file, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            email = row.get("email", "").strip()
            if not email:
                skipped += 1
                continue

            existing = repo.find_by_email(email)
            if existing:
                skipped += 1
                continue

            platform_str = row.get("platform", "amazon").strip().lower()
            try:
                platform = Platform(platform_str)
            except ValueError:
                platform = Platform.AMAZON

            tags_str = row.get("tags", "")
            tag_list = [t.strip() for t in tags_str.split(",") if t.strip()]

            reviewer = Reviewer(
                id=None,
                name=row.get("name", "").strip(),
                email=email,
                platform=platform,
                tags=tag_list,
                notes=row.get("notes", "").strip(),
            )
            repo.add(reviewer)
            added += 1

    console.print(f"[green]Imported {added} reviewers[/green] ({skipped} skipped)")


@cli.command("list-reviewers")
@click.option("--tag", "-t", default=None, help="Filter by tag")
@click.option("--min-score", type=float, default=None, help="Minimum reputation score")
@click.pass_context
def list_reviewers(ctx, tag, min_score):
    """List all reviewers."""
    db_path = get_db_path(ctx)
    repo = ReviewerRepository(db_path)

    if tag:
        reviewers = repo.list_by_tag(tag)
    else:
        reviewers = repo.list_all()

    if min_score is not None:
        reviewers = [r for r in reviewers if r.reputation_score >= min_score]

    display_reviewers(reviewers)


@cli.command("add-book")
@click.argument("title")
@click.option("--author", "-a", required=True, help="Author name")
@click.option("--epub", default="", help="Path to EPUB file")
@click.option("--release-date", default="", help="Release date (YYYY-MM-DD)")
@click.option("--genre", default="", help="Book genre")
@click.option("--asin", default=None, help="Amazon ASIN")
@click.pass_context
def add_book(ctx, title, author, epub, release_date, genre, asin):
    """Register a new book for ARC distribution."""
    db_path = get_db_path(ctx)
    repo = BookRepository(db_path)

    book = ARCBook(
        id=None,
        title=title,
        author=author,
        epub_path=epub,
        release_date=release_date,
        genre=genre,
        asin=asin,
    )
    repo.add(book)
    console.print(f"[green]Added book: {title} by {author}[/green]")


@cli.command("send")
@click.argument("book_title")
@click.argument("reviewer_email")
@click.pass_context
def send(ctx, book_title, reviewer_email):
    """Create a distribution record (send ARC to reviewer)."""
    db_path = get_db_path(ctx)
    book_repo = BookRepository(db_path)
    reviewer_repo = ReviewerRepository(db_path)
    dist_repo = DistributionRepository(db_path)

    book = book_repo.find_by_title(book_title)
    if not book:
        console.print(f"[red]Book not found: {book_title}[/red]")
        return

    reviewer = reviewer_repo.find_by_email(reviewer_email)
    if not reviewer:
        console.print(f"[red]Reviewer not found: {reviewer_email}[/red]")
        return

    existing = dist_repo.find_by_book_and_reviewer(book.id, reviewer.id)
    if existing:
        console.print(f"[yellow]ARC already sent to {reviewer.name} for {book.title}[/yellow]")
        return

    watermark_id = generate_watermark_id()
    dist = Distribution(
        id=None,
        book_id=book.id,
        reviewer_id=reviewer.id,
        status=DistributionStatus.SENT,
        watermark_id=watermark_id,
    )
    dist_repo.add(dist)

    subject, body = arc_offer_email(reviewer, book)
    console.print(f"[green]ARC sent to {reviewer.name} ({reviewer.email})[/green]")
    console.print(f"[dim]Watermark ID: {watermark_id}[/dim]")
    console.print(f"\n[bold]Email draft:[/bold]\nSubject: {subject}\n\n{body}")


@cli.command("send-batch")
@click.argument("book_title")
@click.option("--count", "-n", type=int, default=20, help="Number of reviewers")
@click.option("--min-score", type=float, default=0, help="Minimum reputation score")
@click.pass_context
def send_batch(ctx, book_title, count, min_score):
    """Distribute ARCs to top-rated reviewers."""
    db_path = get_db_path(ctx)
    book_repo = BookRepository(db_path)
    reviewer_repo = ReviewerRepository(db_path)
    dist_repo = DistributionRepository(db_path)

    book = book_repo.find_by_title(book_title)
    if not book:
        console.print(f"[red]Book not found: {book_title}[/red]")
        return

    from arc_manager.tracker import suggest_reviewers
    candidates = suggest_reviewers(db_path, book.id, count=count * 2)
    if min_score > 0:
        candidates = [r for r in candidates if r.reputation_score >= min_score]
    candidates = candidates[:count]

    if not candidates:
        console.print("[yellow]No eligible reviewers found.[/yellow]")
        return

    sent = 0
    for reviewer in candidates:
        watermark_id = generate_watermark_id()
        dist = Distribution(
            id=None,
            book_id=book.id,
            reviewer_id=reviewer.id,
            status=DistributionStatus.SENT,
            watermark_id=watermark_id,
        )
        dist_repo.add(dist)
        sent += 1

    console.print(f"[green]Sent ARCs to {sent} reviewers for {book.title}[/green]")


@cli.command("mark")
@click.argument("book_title")
@click.argument("reviewer_email")
@click.option("--status", "-s", required=True,
              type=click.Choice(["downloaded", "reviewed", "ghosted", "declined"]))
@click.option("--review-url", default=None, help="URL of the review")
@click.option("--rating", type=float, default=None, help="Review rating (1-5)")
@click.pass_context
def mark(ctx, book_title, reviewer_email, status, review_url, rating):
    """Update the status of a distribution."""
    db_path = get_db_path(ctx)
    book_repo = BookRepository(db_path)
    reviewer_repo = ReviewerRepository(db_path)
    dist_repo = DistributionRepository(db_path)

    book = book_repo.find_by_title(book_title)
    if not book:
        console.print(f"[red]Book not found: {book_title}[/red]")
        return

    reviewer = reviewer_repo.find_by_email(reviewer_email)
    if not reviewer:
        console.print(f"[red]Reviewer not found: {reviewer_email}[/red]")
        return

    dist = dist_repo.find_by_book_and_reviewer(book.id, reviewer.id)
    if not dist:
        console.print(f"[red]No distribution found for {reviewer.name} / {book.title}[/red]")
        return

    new_status = DistributionStatus(status)
    dist_repo.update_status(dist.id, new_status, review_url=review_url, review_rating=rating)
    console.print(f"[green]Updated {reviewer.name}: {status}[/green]")

    # Recalculate reputation scores
    update_reputation_scores(db_path)


@cli.command("status")
@click.argument("book_title")
@click.pass_context
def status(ctx, book_title):
    """Show distribution dashboard for a book."""
    db_path = get_db_path(ctx)
    book_repo = BookRepository(db_path)
    reviewer_repo = ReviewerRepository(db_path)
    dist_repo = DistributionRepository(db_path)

    book = book_repo.find_by_title(book_title)
    if not book:
        console.print(f"[red]Book not found: {book_title}[/red]")
        return

    dists = dist_repo.get_by_book(book.id)
    reviewers = {r.id: r for r in reviewer_repo.list_all()}
    stats = dist_repo.get_stats(book.id)

    display_stats(stats, title=f"Stats: {book.title}")
    console.print()
    display_distributions(dists, reviewers=reviewers, book=book)


@cli.command("overdue")
@click.argument("book_title", required=False, default=None)
@click.option("--days", "-d", type=int, default=14, help="Days threshold")
@click.pass_context
def overdue(ctx, book_title, days):
    """Show overdue ARC distributions."""
    db_path = get_db_path(ctx)
    book_repo = BookRepository(db_path)
    dist_repo = DistributionRepository(db_path)
    reviewer_repo = ReviewerRepository(db_path)

    book_id = None
    if book_title:
        book = book_repo.find_by_title(book_title)
        if not book:
            console.print(f"[red]Book not found: {book_title}[/red]")
            return
        book_id = book.id

    overdue_dists = dist_repo.get_overdue(days_threshold=days, book_id=book_id)
    reviewers = {r.id: r for r in reviewer_repo.list_all()}
    display_overdue(overdue_dists, reviewers=reviewers)


@cli.command("remind")
@click.argument("book_title")
@click.option("--type", "reminder_type", type=click.Choice(["download", "review"]),
              default="review", help="Reminder type")
@click.pass_context
def remind(ctx, book_title, reminder_type):
    """Generate reminder emails for overdue ARCs."""
    db_path = get_db_path(ctx)
    book_repo = BookRepository(db_path)
    reviewer_repo = ReviewerRepository(db_path)
    dist_repo = DistributionRepository(db_path)

    book = book_repo.find_by_title(book_title)
    if not book:
        console.print(f"[red]Book not found: {book_title}[/red]")
        return

    overdue_dists = dist_repo.get_overdue(book_id=book.id)
    if not overdue_dists:
        console.print("[green]No overdue distributions to remind.[/green]")
        return

    reviewers = {r.id: r for r in reviewer_repo.list_all()}
    count = 0

    for dist in overdue_dists:
        reviewer = reviewers.get(dist.reviewer_id)
        if not reviewer:
            continue

        if reminder_type == "download" and dist.status == DistributionStatus.SENT:
            subject, body = download_reminder_email(reviewer, book, dist)
        elif reminder_type == "review" and dist.status == DistributionStatus.DOWNLOADED:
            subject, body = review_reminder_email(reviewer, book, dist)
        else:
            continue

        dist_repo.increment_reminder(dist.id)
        console.print(f"\n[bold]To: {reviewer.email}[/bold]")
        console.print(f"Subject: {subject}\n")
        console.print(body)
        console.print("[dim]---[/dim]")
        count += 1

    console.print(f"\n[green]Generated {count} reminder emails.[/green]")


@cli.command("stats")
@click.argument("book_title", required=False, default=None)
@click.pass_context
def stats(ctx, book_title):
    """Show overall or per-book statistics."""
    db_path = get_db_path(ctx)
    dist_repo = DistributionRepository(db_path)

    if book_title:
        book_repo = BookRepository(db_path)
        book = book_repo.find_by_title(book_title)
        if not book:
            console.print(f"[red]Book not found: {book_title}[/red]")
            return
        s = dist_repo.get_stats(book.id)
        display_stats(s, title=f"Stats: {book.title}")
    else:
        s = dist_repo.get_stats()
        display_stats(s, title="Overall ARC Statistics")


@cli.command("reputation")
@click.option("--below", type=float, default=None, help="Show reviewers below this score")
@click.pass_context
def reputation(ctx, below):
    """Show reviewer reputation scores."""
    db_path = get_db_path(ctx)

    # Recalculate first
    update_reputation_scores(db_path)

    repo = ReviewerRepository(db_path)
    reviewers = repo.list_all()

    if below is not None:
        reviewers = [r for r in reviewers if r.reputation_score < below]

    display_reviewers(reviewers)
