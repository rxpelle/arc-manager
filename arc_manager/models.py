"""Data models for ARC Manager."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Optional


class Platform(Enum):
    AMAZON = "amazon"
    GOODREADS = "goodreads"
    BOOKBUB = "bookbub"
    BLOG = "blog"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"


class DistributionStatus(Enum):
    PENDING_SEND = "pending_send"
    SENT = "sent"
    DOWNLOADED = "downloaded"
    REVIEWED = "reviewed"
    GHOSTED = "ghosted"
    DECLINED = "declined"


@dataclass
class Reviewer:
    id: Optional[int]
    name: str
    email: str
    platform: Platform
    reputation_score: float = 50.0
    total_arcs_sent: int = 0
    total_reviews_left: int = 0
    avg_days_to_review: float = 0.0
    notes: str = ""
    added_date: str = field(default_factory=lambda: date.today().isoformat())
    tags: list[str] = field(default_factory=list)


@dataclass
class ARCBook:
    id: Optional[int]
    title: str
    author: str
    epub_path: str = ""
    release_date: str = ""
    genre: str = ""
    asin: Optional[str] = None


@dataclass
class Distribution:
    id: Optional[int]
    book_id: int
    reviewer_id: int
    sent_date: str = field(default_factory=lambda: datetime.now().isoformat())
    download_date: Optional[str] = None
    review_date: Optional[str] = None
    review_url: Optional[str] = None
    review_rating: Optional[float] = None
    status: DistributionStatus = DistributionStatus.PENDING_SEND
    reminder_count: int = 0
    last_reminder_date: Optional[str] = None
    watermark_id: str = ""


@dataclass
class DistributionStats:
    total_sent: int = 0
    total_downloaded: int = 0
    total_reviewed: int = 0
    total_ghosted: int = 0
    avg_days_to_review: float = 0.0
    review_rate_pct: float = 0.0
