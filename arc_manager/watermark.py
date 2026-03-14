"""Watermark ID generation for ARC copies."""

import uuid


def generate_watermark_id() -> str:
    """Generate a unique short watermark ID."""
    return uuid.uuid4().hex[:12].upper()


def watermark_text(reviewer_name: str, watermark_id: str) -> str:
    """Generate the watermark text string for embedding in an ARC copy."""
    return f"ARC Copy - {reviewer_name} - ID: {watermark_id}"
