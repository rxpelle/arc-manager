"""Tests for CLI commands."""

import csv
import os
import tempfile

from click.testing import CliRunner

from arc_manager.cli import cli
from arc_manager.db import (
    BookRepository,
    DistributionRepository,
    ReviewerRepository,
    init_db,
)
from arc_manager.models import (
    ARCBook,
    Distribution,
    DistributionStatus,
    Platform,
    Reviewer,
)
from arc_manager.watermark import generate_watermark_id


def _get_db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    return path


class TestCLI:
    def setup_method(self):
        self.db_path = _get_db()
        self.runner = CliRunner()
        self.base_args = ["--db", self.db_path]

    def teardown_method(self):
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)

    def _invoke(self, args):
        return self.runner.invoke(cli, self.base_args + args)

    def test_add_reviewer(self):
        result = self._invoke(["add-reviewer", "Jane Smith", "jane@test.com",
                               "--platform", "amazon", "--tags", "thriller,fast"])
        assert result.exit_code == 0
        assert "Added reviewer" in result.output

    def test_add_reviewer_duplicate(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        result = self._invoke(["add-reviewer", "Jane Again", "jane@test.com"])
        assert "already exists" in result.output

    def test_list_reviewers(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        result = self._invoke(["list-reviewers"])
        assert result.exit_code == 0
        assert "Jane" in result.output

    def test_list_reviewers_by_tag(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com", "--tags", "thriller"])
        self._invoke(["add-reviewer", "Bob", "bob@test.com", "--tags", "romance"])
        result = self._invoke(["list-reviewers", "--tag", "thriller"])
        assert "Jane" in result.output

    def test_import_reviewers(self):
        # Create a CSV file
        fd, csv_path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            with open(csv_path, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["name", "email", "platform", "tags", "notes"])
                writer.writeheader()
                writer.writerow({"name": "Alice", "email": "alice@test.com",
                                 "platform": "amazon", "tags": "sci-fi", "notes": ""})
                writer.writerow({"name": "Bob", "email": "bob@test.com",
                                 "platform": "goodreads", "tags": "", "notes": "slow reader"})

            result = self._invoke(["import-reviewers", csv_path])
            assert result.exit_code == 0
            assert "Imported 2" in result.output
        finally:
            os.unlink(csv_path)

    def test_import_reviewers_skip_duplicates(self):
        self._invoke(["add-reviewer", "Alice", "alice@test.com"])

        fd, csv_path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            with open(csv_path, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["name", "email", "platform", "tags", "notes"])
                writer.writeheader()
                writer.writerow({"name": "Alice", "email": "alice@test.com",
                                 "platform": "amazon", "tags": "", "notes": ""})
                writer.writerow({"name": "Bob", "email": "bob@test.com",
                                 "platform": "amazon", "tags": "", "notes": ""})

            result = self._invoke(["import-reviewers", csv_path])
            assert "Imported 1" in result.output
            assert "1 skipped" in result.output
        finally:
            os.unlink(csv_path)

    def test_add_book(self):
        result = self._invoke(["add-book", "The First Key", "--author", "Randy",
                               "--release-date", "2026-06-01", "--genre", "thriller"])
        assert result.exit_code == 0
        assert "Added book" in result.output

    def test_send(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        self._invoke(["add-book", "Test Book", "--author", "Auth"])
        result = self._invoke(["send", "Test Book", "jane@test.com"])
        assert result.exit_code == 0
        assert "ARC sent" in result.output
        assert "Watermark" in result.output

    def test_send_book_not_found(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        result = self._invoke(["send", "Nonexistent", "jane@test.com"])
        assert "Book not found" in result.output

    def test_send_reviewer_not_found(self):
        self._invoke(["add-book", "Test Book", "--author", "Auth"])
        result = self._invoke(["send", "Test Book", "nobody@test.com"])
        assert "Reviewer not found" in result.output

    def test_send_batch(self):
        self._invoke(["add-book", "Test Book", "--author", "Auth"])
        for i in range(5):
            self._invoke(["add-reviewer", f"Rev {i}", f"rev{i}@test.com"])
        result = self._invoke(["send-batch", "Test Book", "--count", "3"])
        assert result.exit_code == 0
        assert "Sent ARCs to 3" in result.output

    def test_mark_status(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        self._invoke(["add-book", "Test Book", "--author", "Auth"])
        self._invoke(["send", "Test Book", "jane@test.com"])
        result = self._invoke(["mark", "Test Book", "jane@test.com",
                               "--status", "reviewed", "--rating", "5",
                               "--review-url", "https://amazon.com/review"])
        assert result.exit_code == 0
        assert "Updated" in result.output

    def test_status_dashboard(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        self._invoke(["add-book", "Test Book", "--author", "Auth"])
        self._invoke(["send", "Test Book", "jane@test.com"])
        result = self._invoke(["status", "Test Book"])
        assert result.exit_code == 0

    def test_stats(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        self._invoke(["add-book", "Test Book", "--author", "Auth"])
        self._invoke(["send", "Test Book", "jane@test.com"])
        result = self._invoke(["stats"])
        assert result.exit_code == 0
        assert "Total Sent" in result.output

    def test_stats_per_book(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        self._invoke(["add-book", "Test Book", "--author", "Auth"])
        self._invoke(["send", "Test Book", "jane@test.com"])
        result = self._invoke(["stats", "Test Book"])
        assert result.exit_code == 0

    def test_overdue(self):
        result = self._invoke(["overdue"])
        assert result.exit_code == 0

    def test_reputation(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        result = self._invoke(["reputation"])
        assert result.exit_code == 0

    def test_remind(self):
        self._invoke(["add-reviewer", "Jane", "jane@test.com"])
        self._invoke(["add-book", "Test Book", "--author", "Auth"])
        result = self._invoke(["remind", "Test Book"])
        assert result.exit_code == 0
