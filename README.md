# 🧹 Lead Data Cleaning Pipeline

A production-ready Python CLI for cleaning messy lead-generation datasets. Built to handle the real-world messiness of scraped and manually entered B2B contact data: inconsistent formatting, duplicates, invalid emails, and missing required fields.

## Features

- **Email normalization** — lowercases, strips whitespace, validates format via regex
- **Phone normalization** — strips formatting characters, validates digit length (7–15), preserves international prefixes
- **Company name normalization** — title-case, collapses whitespace
- **Configurable deduplication** — deduplicate on any combination of columns
- **Required field flagging** — marks rows missing critical fields without dropping them
- **Validation report** — auto-generates a Markdown summary alongside the cleaned file

## Installation

```bash
pip install pandas openpyxl
```

## Usage

```bash
python cleaner.py --input raw_leads.csv --output clean_leads.csv
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--input` | required | Path to raw CSV or XLSX |
| `--output` | required | Path for the cleaned CSV output |
| `--dedup-on` | `email,phone` | Columns used for duplicate detection |
| `--require` | `email,company` | Columns that must be non-null |

### Example

```bash
python cleaner.py \
  --input data/raw_saas_leads.csv \
  --output data/clean_saas_leads.csv \
  --dedup-on email \
  --require email,company,phone
```

**Output:**
```
Loading data/raw_saas_leads.csv …
  → 847 rows, 8 columns
  → 23 duplicate rows removed
✓ Cleaned data  → data/clean_saas_leads.csv
✓ Report        → data/clean_saas_leads.report.md
```

## Validation Report

Each run produces a `.report.md` alongside the cleaned file:

```markdown
# Data Cleaning Report

**Output file:** `clean_saas_leads.csv`

- Total rows after cleaning: **824**
- Duplicates removed: **23**
- Rows with all required fields: **801**

## Null counts per column

| Column  | Nulls |
|---------|-------|
| email   | 0     |
| phone   | 18    |
| company | 5     |
```

## Running Tests

```bash
pip install pytest
pytest test_cleaner.py -v
```

## Project Context

Built to support a B2B lead generation workflow where raw data arrives from multiple sources (scrapers, manual entry, CRM exports) with inconsistent formatting. The pipeline was designed to be idempotent — running it twice on the same file produces the same output.

## Tech Stack

- Python 3.11+
- pandas 2.x
- openpyxl (for Excel support)
- pytest (testing)
