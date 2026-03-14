# ARC Manager

CLI tool for self-published authors to manage Advance Reader Copy distribution. Track reviewers, send watermarked copies, monitor review status, and send reminders.

## Installation

```bash
pip install -e .
```

## Usage

### Manage Reviewers

```bash
# Add a reviewer
arc-manager add-reviewer "Jane Smith" "jane@example.com" --platform amazon --tags "top-reviewer,thriller-fan"

# Bulk import from CSV (columns: name, email, platform, tags, notes)
arc-manager import-reviewers reviewers.csv

# List reviewers
arc-manager list-reviewers
arc-manager list-reviewers --tag thriller-fan --min-score 50
```

### Manage Books

```bash
arc-manager add-book "The First Key" --author "Randy Pellegrini" --epub ./book.epub --release-date 2026-06-01
```

### Distribute ARCs

```bash
# Send to a specific reviewer
arc-manager send "The First Key" "jane@example.com"

# Batch send to top-rated reviewers
arc-manager send-batch "The First Key" --count 20 --min-score 60
```

### Track Status

```bash
# Update distribution status
arc-manager mark "The First Key" "jane@example.com" --status reviewed --review-url "https://amazon.com/..." --rating 5

# View distribution dashboard
arc-manager status "The First Key"

# Check overdue ARCs
arc-manager overdue "The First Key" --days 14

# Generate reminder emails
arc-manager remind "The First Key" --type review
```

### Analytics

```bash
# Overall statistics
arc-manager stats

# Per-book statistics
arc-manager stats "The First Key"

# Reviewer reputation scores
arc-manager reputation
arc-manager reputation --below 50
```

## Data Storage

Data is stored in SQLite at `~/.arc-manager/arcs.db` by default.

## License

MIT
