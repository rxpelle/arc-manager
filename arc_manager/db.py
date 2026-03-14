"""SQLite database layer for ARC Manager."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from typing import Optional

from arc_manager.models import (
    ARCBook,
    Distribution,
    DistributionStats,
    DistributionStatus,
    Platform,
    Reviewer,
)


SCHEMA = """
CREATE TABLE IF NOT EXISTS reviewers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    platform TEXT NOT NULL,
    reputation_score REAL DEFAULT 50.0,
    total_arcs_sent INTEGER DEFAULT 0,
    total_reviews_left INTEGER DEFAULT 0,
    avg_days_to_review REAL DEFAULT 0.0,
    notes TEXT DEFAULT '',
    added_date TEXT NOT NULL,
    tags TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    epub_path TEXT DEFAULT '',
    release_date TEXT DEFAULT '',
    genre TEXT DEFAULT '',
    asin TEXT
);

CREATE TABLE IF NOT EXISTS distributions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    reviewer_id INTEGER NOT NULL,
    sent_date TEXT NOT NULL,
    download_date TEXT,
    review_date TEXT,
    review_url TEXT,
    review_rating REAL,
    status TEXT NOT NULL DEFAULT 'pending_send',
    reminder_count INTEGER DEFAULT 0,
    last_reminder_date TEXT,
    watermark_id TEXT NOT NULL,
    FOREIGN KEY (book_id) REFERENCES books(id),
    FOREIGN KEY (reviewer_id) REFERENCES reviewers(id)
);
"""


def init_db(db_path: str) -> None:
    """Initialize the database schema."""
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    conn.close()


def get_connection(db_path: str) -> sqlite3.Connection:
    """Get a database connection."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _row_to_reviewer(row: sqlite3.Row) -> Reviewer:
    tags = [t.strip() for t in row["tags"].split(",") if t.strip()] if row["tags"] else []
    return Reviewer(
        id=row["id"],
        name=row["name"],
        email=row["email"],
        platform=Platform(row["platform"]),
        reputation_score=row["reputation_score"],
        total_arcs_sent=row["total_arcs_sent"],
        total_reviews_left=row["total_reviews_left"],
        avg_days_to_review=row["avg_days_to_review"],
        notes=row["notes"],
        added_date=row["added_date"],
        tags=tags,
    )


def _row_to_book(row: sqlite3.Row) -> ARCBook:
    return ARCBook(
        id=row["id"],
        title=row["title"],
        author=row["author"],
        epub_path=row["epub_path"],
        release_date=row["release_date"],
        genre=row["genre"],
        asin=row["asin"],
    )


def _row_to_distribution(row: sqlite3.Row) -> Distribution:
    return Distribution(
        id=row["id"],
        book_id=row["book_id"],
        reviewer_id=row["reviewer_id"],
        sent_date=row["sent_date"],
        download_date=row["download_date"],
        review_date=row["review_date"],
        review_url=row["review_url"],
        review_rating=row["review_rating"],
        status=DistributionStatus(row["status"]),
        reminder_count=row["reminder_count"],
        last_reminder_date=row["last_reminder_date"],
        watermark_id=row["watermark_id"],
    )


# --- Reviewer Repository ---

class ReviewerRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def add(self, reviewer: Reviewer) -> Reviewer:
        conn = get_connection(self.db_path)
        try:
            tags_str = ",".join(reviewer.tags)
            cursor = conn.execute(
                """INSERT INTO reviewers (name, email, platform, reputation_score,
                   total_arcs_sent, total_reviews_left, avg_days_to_review,
                   notes, added_date, tags)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (reviewer.name, reviewer.email, reviewer.platform.value,
                 reviewer.reputation_score, reviewer.total_arcs_sent,
                 reviewer.total_reviews_left, reviewer.avg_days_to_review,
                 reviewer.notes, reviewer.added_date, tags_str),
            )
            conn.commit()
            reviewer.id = cursor.lastrowid
            return reviewer
        finally:
            conn.close()

    def find_by_email(self, email: str) -> Optional[Reviewer]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM reviewers WHERE email = ?", (email,)).fetchone()
            return _row_to_reviewer(row) if row else None
        finally:
            conn.close()

    def find_by_name(self, name: str) -> list[Reviewer]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM reviewers WHERE name LIKE ?", (f"%{name}%",)
            ).fetchall()
            return [_row_to_reviewer(r) for r in rows]
        finally:
            conn.close()

    def list_all(self) -> list[Reviewer]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute("SELECT * FROM reviewers ORDER BY reputation_score DESC").fetchall()
            return [_row_to_reviewer(r) for r in rows]
        finally:
            conn.close()

    def update_reputation(self, reviewer_id: int, score: float) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                "UPDATE reviewers SET reputation_score = ? WHERE id = ?",
                (score, reviewer_id),
            )
            conn.commit()
        finally:
            conn.close()

    def update_stats(self, reviewer_id: int, total_arcs_sent: int,
                     total_reviews_left: int, avg_days: float) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """UPDATE reviewers SET total_arcs_sent = ?, total_reviews_left = ?,
                   avg_days_to_review = ? WHERE id = ?""",
                (total_arcs_sent, total_reviews_left, avg_days, reviewer_id),
            )
            conn.commit()
        finally:
            conn.close()

    def delete(self, reviewer_id: int) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute("DELETE FROM reviewers WHERE id = ?", (reviewer_id,))
            conn.commit()
        finally:
            conn.close()

    def search(self, query: str) -> list[Reviewer]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM reviewers WHERE name LIKE ? OR email LIKE ? OR notes LIKE ?",
                (f"%{query}%", f"%{query}%", f"%{query}%"),
            ).fetchall()
            return [_row_to_reviewer(r) for r in rows]
        finally:
            conn.close()

    def list_by_tag(self, tag: str) -> list[Reviewer]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM reviewers WHERE tags LIKE ? ORDER BY reputation_score DESC",
                (f"%{tag}%",),
            ).fetchall()
            return [_row_to_reviewer(r) for r in rows]
        finally:
            conn.close()


# --- Book Repository ---

class BookRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def add(self, book: ARCBook) -> ARCBook:
        conn = get_connection(self.db_path)
        try:
            cursor = conn.execute(
                """INSERT INTO books (title, author, epub_path, release_date, genre, asin)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (book.title, book.author, book.epub_path, book.release_date,
                 book.genre, book.asin),
            )
            conn.commit()
            book.id = cursor.lastrowid
            return book
        finally:
            conn.close()

    def find_by_title(self, title: str) -> Optional[ARCBook]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT * FROM books WHERE title LIKE ?", (f"%{title}%",)
            ).fetchone()
            return _row_to_book(row) if row else None
        finally:
            conn.close()

    def list_all(self) -> list[ARCBook]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute("SELECT * FROM books ORDER BY release_date DESC").fetchall()
            return [_row_to_book(r) for r in rows]
        finally:
            conn.close()

    def delete(self, book_id: int) -> None:
        conn = get_connection(self.db_path)
        try:
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
            conn.commit()
        finally:
            conn.close()


# --- Distribution Repository ---

class DistributionRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def add(self, dist: Distribution) -> Distribution:
        conn = get_connection(self.db_path)
        try:
            cursor = conn.execute(
                """INSERT INTO distributions (book_id, reviewer_id, sent_date,
                   download_date, review_date, review_url, review_rating,
                   status, reminder_count, last_reminder_date, watermark_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (dist.book_id, dist.reviewer_id, dist.sent_date,
                 dist.download_date, dist.review_date, dist.review_url,
                 dist.review_rating, dist.status.value, dist.reminder_count,
                 dist.last_reminder_date, dist.watermark_id),
            )
            conn.commit()
            dist.id = cursor.lastrowid
            return dist
        finally:
            conn.close()

    def update_status(self, dist_id: int, status: DistributionStatus,
                      review_url: Optional[str] = None,
                      review_rating: Optional[float] = None) -> None:
        conn = get_connection(self.db_path)
        try:
            now = datetime.now().isoformat()
            updates = ["status = ?"]
            params: list = [status.value]

            if status == DistributionStatus.DOWNLOADED:
                updates.append("download_date = ?")
                params.append(now)
            elif status == DistributionStatus.REVIEWED:
                updates.append("review_date = ?")
                params.append(now)
                if review_url:
                    updates.append("review_url = ?")
                    params.append(review_url)
                if review_rating is not None:
                    updates.append("review_rating = ?")
                    params.append(review_rating)

            params.append(dist_id)
            sql = f"UPDATE distributions SET {', '.join(updates)} WHERE id = ?"
            conn.execute(sql, params)
            conn.commit()
        finally:
            conn.close()

    def increment_reminder(self, dist_id: int) -> None:
        conn = get_connection(self.db_path)
        try:
            now = datetime.now().isoformat()
            conn.execute(
                "UPDATE distributions SET reminder_count = reminder_count + 1, last_reminder_date = ? WHERE id = ?",
                (now, dist_id),
            )
            conn.commit()
        finally:
            conn.close()

    def get_by_book(self, book_id: int) -> list[Distribution]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM distributions WHERE book_id = ?", (book_id,)
            ).fetchall()
            return [_row_to_distribution(r) for r in rows]
        finally:
            conn.close()

    def get_by_reviewer(self, reviewer_id: int) -> list[Distribution]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM distributions WHERE reviewer_id = ?", (reviewer_id,)
            ).fetchall()
            return [_row_to_distribution(r) for r in rows]
        finally:
            conn.close()

    def find_by_book_and_reviewer(self, book_id: int, reviewer_id: int) -> Optional[Distribution]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT * FROM distributions WHERE book_id = ? AND reviewer_id = ?",
                (book_id, reviewer_id),
            ).fetchone()
            return _row_to_distribution(row) if row else None
        finally:
            conn.close()

    def get_stats(self, book_id: Optional[int] = None) -> DistributionStats:
        conn = get_connection(self.db_path)
        try:
            where = "WHERE book_id = ?" if book_id else ""
            params = (book_id,) if book_id else ()

            total = conn.execute(
                f"SELECT COUNT(*) FROM distributions {where}", params
            ).fetchone()[0]

            downloaded = conn.execute(
                f"SELECT COUNT(*) FROM distributions {where} {'AND' if where else 'WHERE'} status IN ('downloaded', 'reviewed')",
                params,
            ).fetchone()[0]

            reviewed = conn.execute(
                f"SELECT COUNT(*) FROM distributions {where} {'AND' if where else 'WHERE'} status = 'reviewed'",
                params,
            ).fetchone()[0]

            ghosted = conn.execute(
                f"SELECT COUNT(*) FROM distributions {where} {'AND' if where else 'WHERE'} status = 'ghosted'",
                params,
            ).fetchone()[0]

            # Average days to review for reviewed distributions
            avg_query = f"""
                SELECT AVG(julianday(review_date) - julianday(sent_date))
                FROM distributions {where} {'AND' if where else 'WHERE'} status = 'reviewed'
                AND review_date IS NOT NULL AND sent_date IS NOT NULL
            """
            avg_row = conn.execute(avg_query, params).fetchone()
            avg_days = avg_row[0] if avg_row[0] is not None else 0.0

            review_rate = (reviewed / total * 100) if total > 0 else 0.0

            return DistributionStats(
                total_sent=total,
                total_downloaded=downloaded,
                total_reviewed=reviewed,
                total_ghosted=ghosted,
                avg_days_to_review=round(avg_days, 1),
                review_rate_pct=round(review_rate, 1),
            )
        finally:
            conn.close()

    def get_overdue(self, days_threshold: int = 14,
                    book_id: Optional[int] = None) -> list[Distribution]:
        conn = get_connection(self.db_path)
        try:
            cutoff = (datetime.now() - timedelta(days=days_threshold)).isoformat()
            if book_id:
                rows = conn.execute(
                    """SELECT * FROM distributions
                       WHERE book_id = ? AND status IN ('sent', 'downloaded')
                       AND sent_date < ?""",
                    (book_id, cutoff),
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT * FROM distributions
                       WHERE status IN ('sent', 'downloaded')
                       AND sent_date < ?""",
                    (cutoff,),
                ).fetchall()
            return [_row_to_distribution(r) for r in rows]
        finally:
            conn.close()

    def mark_ghosted(self, days_threshold: int = 30) -> int:
        conn = get_connection(self.db_path)
        try:
            cutoff = (datetime.now() - timedelta(days=days_threshold)).isoformat()
            cursor = conn.execute(
                """UPDATE distributions SET status = 'ghosted'
                   WHERE status IN ('sent', 'downloaded')
                   AND sent_date < ?""",
                (cutoff,),
            )
            conn.commit()
            return cursor.rowcount
        finally:
            conn.close()
