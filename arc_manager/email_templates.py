"""Email templates for ARC communications."""

from arc_manager.models import ARCBook, Distribution, Reviewer


def arc_offer_email(reviewer: Reviewer, book: ARCBook) -> tuple[str, str]:
    """Generate subject and body for an initial ARC offer."""
    subject = f"Free ARC: {book.title} by {book.author}"
    body = f"""Hi {reviewer.name},

I'd love to offer you a free Advance Reader Copy of my upcoming book, "{book.title}."

{f'Release date: {book.release_date}' if book.release_date else ''}
{f'Genre: {book.genre}' if book.genre else ''}

In exchange, I'd appreciate an honest review on {reviewer.platform.value.title()} around release day. No pressure to leave a positive review -- I just want your honest thoughts.

If you're interested, just reply to this email and I'll send you the ARC right away.

Thanks for your time!

Best,
{book.author}"""
    return subject, body


def download_reminder_email(reviewer: Reviewer, book: ARCBook,
                            dist: Distribution) -> tuple[str, str]:
    """Generate subject and body for a download reminder."""
    subject = f"Reminder: Your ARC of {book.title} is waiting"
    body = f"""Hi {reviewer.name},

Just a quick reminder that your Advance Reader Copy of "{book.title}" is ready for download. I sent it over on {dist.sent_date[:10]} but haven't seen a download yet.

Would you still like to read and review it? If so, let me know and I'll resend the link.

If your schedule has changed, no worries at all -- just let me know.

Best,
{book.author}"""
    return subject, body


def review_reminder_email(reviewer: Reviewer, book: ARCBook,
                          dist: Distribution) -> tuple[str, str]:
    """Generate subject and body for a gentle review reminder."""
    subject = f"Quick check-in: {book.title}"
    body = f"""Hi {reviewer.name},

I hope you've been enjoying "{book.title}"! I noticed you downloaded your ARC and wanted to check in.

If you've had a chance to finish it, I'd really appreciate a quick review on {reviewer.platform.value.title()}. Even a sentence or two makes a huge difference for indie authors.

{f'The book is live on Amazon (ASIN: {book.asin}) if you need the link.' if book.asin else ''}

No rush if you're still reading -- just wanted to touch base.

Thanks so much,
{book.author}"""
    return subject, body


def thank_you_email(reviewer: Reviewer, book: ARCBook,
                    dist: Distribution) -> tuple[str, str]:
    """Generate subject and body for a thank-you after reviewing."""
    subject = f"Thank you for reviewing {book.title}!"
    body = f"""Hi {reviewer.name},

Thank you so much for taking the time to review "{book.title}"!{f' I saw your {dist.review_rating}-star review and' if dist.review_rating else ''} I really appreciate your honest feedback.

Reviews are the lifeblood of indie publishing, and yours makes a real difference. I'll definitely keep you in mind for future ARCs.

Thanks again,
{book.author}"""
    return subject, body
