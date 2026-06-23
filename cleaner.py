"""
data_cleaner.py
---------------
A reusable Pandas pipeline for cleaning messy lead-generation datasets.
Handles duplicates, null inference, phone/email normalization, and exports
a validation report alongside the cleaned file.

Usage:
    python cleaner.py --input raw_leads.csv --output clean_leads.csv
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd


# ─── Normalizers ────────────────────────────────────────────────────────────

def normalize_email(email: str) -> str | None:
    """Lowercase, strip whitespace, return None if invalid format."""
    if not isinstance(email, str):
        return None
    email = email.strip().lower()
    pattern = r"^[\w\.\+\-]+@[\w\-]+\.[a-z]{2,}$"
    return email if re.match(pattern, email) else None


def normalize_phone(phone: str) -> str | None:
    """
    Strip everything but digits. Return None if result is not 7–15 digits.
    Keeps international format if present (e.g. +593...).
    """
    if not isinstance(phone, str):
        return None
    digits = re.sub(r"[^\d\+]", "", phone.strip())
    pure_digits = digits.lstrip("+")
    if 7 <= len(pure_digits) <= 15:
        return digits
    return None


def normalize_company_name(name: str) -> str | None:
    """Title-case, collapse internal whitespace, strip punctuation edges."""
    if not isinstance(name, str):
        return None
    name = re.sub(r"\s+", " ", name.strip())
    name = name.title()
    return name if name else None


# ─── Core pipeline ───────────────────────────────────────────────────────────

def load_data(path: Path) -> pd.DataFrame:
    """Load CSV or Excel. Auto-detects by extension."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(path, dtype=str)  # dtype=str prevents silent int-coercion
    elif suffix in (".xlsx", ".xls"):
        df = pd.read_excel(path, dtype=str)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def deduplicate(df: pd.DataFrame, subset: list[str]) -> tuple[pd.DataFrame, int]:
    """Drop exact duplicates on `subset` columns. Returns cleaned df + count removed."""
    before = len(df)
    df = df.drop_duplicates(subset=[c for c in subset if c in df.columns], keep="first")
    return df, before - len(df)


def apply_normalizers(df: pd.DataFrame) -> pd.DataFrame:
    """Apply column-specific normalizers where columns exist."""
    column_map = {
        "email": normalize_email,
        "phone": normalize_phone,
        "company": normalize_company_name,
        "company_name": normalize_company_name,
    }
    for col, fn in column_map.items():
        if col in df.columns:
            df[col] = df[col].apply(fn)
    return df


def flag_nulls(df: pd.DataFrame, required: list[str]) -> pd.DataFrame:
    """Add a boolean `_has_required_fields` column."""
    present = [c for c in required if c in df.columns]
    df["_has_required_fields"] = df[present].notna().all(axis=1)
    return df


def generate_report(df: pd.DataFrame, dupes_removed: int) -> dict:
    """Build a summary dict for the validation report."""
    report = {
        "total_rows": len(df),
        "duplicates_removed": dupes_removed,
        "complete_rows": int(df["_has_required_fields"].sum()) if "_has_required_fields" in df.columns else "N/A",
        "null_counts": df.isnull().sum().to_dict(),
    }
    return report


def save_outputs(df: pd.DataFrame, report: dict, output_path: Path) -> None:
    """Save the cleaned CSV and a markdown validation report."""
    df.to_csv(output_path, index=False)

    report_path = output_path.with_suffix(".report.md")
    lines = [
        "# Data Cleaning Report\n",
        f"**Output file:** `{output_path.name}`\n",
        f"- Total rows after cleaning: **{report['total_rows']}**",
        f"- Duplicates removed: **{report['duplicates_removed']}**",
        f"- Rows with all required fields: **{report['complete_rows']}**\n",
        "## Null counts per column\n",
        "| Column | Nulls |",
        "|--------|-------|",
    ]
    for col, count in report["null_counts"].items():
        lines.append(f"| `{col}` | {count} |")

    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"✓ Cleaned data  → {output_path}")
    print(f"✓ Report        → {report_path}")


# ─── CLI ─────────────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(description="Clean a lead-generation CSV/XLSX dataset.")
    parser.add_argument("--input",    required=True, help="Path to raw input file (.csv or .xlsx)")
    parser.add_argument("--output",   required=True, help="Path for cleaned output (.csv)")
    parser.add_argument("--dedup-on", default="email,phone",
                        help="Comma-separated columns for deduplication (default: email,phone)")
    parser.add_argument("--require",  default="email,company",
                        help="Comma-separated columns that must be non-null (default: email,company)")
    return parser.parse_args()


def main():
    args = parse_args()
    input_path  = Path(args.input)
    output_path = Path(args.output)
    dedup_cols  = [c.strip() for c in args.dedup_on.split(",")]
    required    = [c.strip() for c in args.require.split(",")]

    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Loading {input_path} …")
    df = load_data(input_path)
    print(f"  → {len(df)} rows, {len(df.columns)} columns")

    df, dupes = deduplicate(df, subset=dedup_cols)
    print(f"  → {dupes} duplicate rows removed")

    df = apply_normalizers(df)
    df = flag_nulls(df, required=required)

    report = generate_report(df, dupes)
    save_outputs(df, report, output_path)


if __name__ == "__main__":
    main()
