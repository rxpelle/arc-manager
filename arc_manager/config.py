"""Configuration for ARC Manager."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Config:
    db_path: str = ""
    default_reminder_days: int = 14
    default_ghost_days: int = 30

    def __post_init__(self):
        if not self.db_path:
            config_dir = Path.home() / ".arc-manager"
            config_dir.mkdir(parents=True, exist_ok=True)
            self.db_path = str(config_dir / "arcs.db")


def get_config(db_path: str = "") -> Config:
    """Get configuration, optionally overriding db_path."""
    return Config(db_path=db_path)
