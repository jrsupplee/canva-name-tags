#!/usr/bin/env python3
"""
canva_nametags.py

Transform a standard CSV into a Canva Bulk Create CSV where multiple
source rows are packed into a single output row (one output row = one page).

Usage examples
--------------
# 9 cards per page, fields FirstName and LastName, trim whitespace
python canva_nametags.py input.csv output.csv \
    --fields FirstName LastName \
    --cards-per-page 9 \
    --trim

# 4 cards per page, all columns used, no trimming
python canva_nametags.py input.csv output.csv --cards-per-page 4
"""

import csv
import math
import sys
import fire


def transform(
    input_file: str,
    output_file: str,
    fields=None,
    cards_per_page: int = 9,
    trim: bool = False,
) -> None:
    """
    Transform a source CSV into a Canva Bulk Create CSV.

    Parameters
    ----------
    input_file     : Path to the source CSV file.
    output_file    : Path for the generated Canva CSV file.
    fields         : Columns to include — comma-separated string ("A,B,C") or
                     repeated values ("--fields A B C" via Fire).
                     Defaults to all columns.
    cards_per_page : Number of cards (source rows) packed into each output row.
    trim           : Strip leading/trailing whitespace from every cell value.
    """

    # Normalise the `fields` argument regardless of how Fire delivered it:
    # could be None, a plain string ("A,B"), a tuple, or a list.
    if fields is None:
        normalised_fields: list[str] | None = None
    elif isinstance(fields, (list, tuple)):
        normalised_fields = [str(f).strip() for f in fields]
    else:
        # Single string — may be comma-separated
        normalised_fields = [f.strip()
                             for f in str(fields).split(",") if f.strip()]
    fields = normalised_fields  # shadow the parameter for the rest of the function

    if cards_per_page < 1:
        sys.exit("Error: --cards-per-page must be at least 1.")

    # ── Read source data ──────────────────────────────────────────────────────
    with open(input_file, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        source_rows = list(reader)
        source_fields = reader.fieldnames or []

    if not source_rows:
        sys.exit("Error: input file is empty.")

    # ── Resolve which fields to use ───────────────────────────────────────────
    if fields:
        missing = [f for f in fields if f not in source_fields]
        if missing:
            sys.exit(
                f"Error: field(s) not found in input: {', '.join(missing)}")
        use_fields = fields
    else:
        use_fields = list(source_fields)

    # ── Build output header  e.g. FirstName1, LastName1, FirstName2, … ────────
    out_header = []
    for n in range(1, cards_per_page + 1):
        for field in use_fields:
            out_header.append(f"{field}{n}")

    # ── Pack source rows into pages ───────────────────────────────────────────
    total_pages = math.ceil(len(source_rows) / cards_per_page)
    out_rows: list[dict] = []

    for page_idx in range(total_pages):
        start = page_idx * cards_per_page
        page_source = source_rows[start: start + cards_per_page]

        out_row: dict[str, str] = {}

        for slot, source_row in enumerate(page_source, start=1):
            for field in use_fields:
                value = source_row.get(field, "")
                if trim:
                    value = value.strip()
                out_row[f"{field}{slot}"] = value

        # Pad remaining slots on the last (possibly partial) page with empty strings
        for slot in range(len(page_source) + 1, cards_per_page + 1):
            for field in use_fields:
                out_row[f"{field}{slot}"] = ""

        out_rows.append(out_row)

    # ── Write output CSV ──────────────────────────────────────────────────────
    with open(output_file, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=out_header)
        writer.writeheader()
        writer.writerows(out_rows)

    # ── Summary ───────────────────────────────────────────────────────────────
    print(f"✓  Read   {len(source_rows)} source row(s) from '{input_file}'")
    print(f"✓  Wrote  {len(out_rows)} page(s)  →  '{output_file}'")
    print(f"   Fields : {', '.join(use_fields)}")
    print(f"   Cards/page : {cards_per_page}   |   Trim : {trim}")
    last_page_cards = len(source_rows) % cards_per_page or cards_per_page
    if last_page_cards != cards_per_page:
        print(f"   Note: last page has {last_page_cards} card(s); "
              f"{cards_per_page - last_page_cards} slot(s) left blank.")


def main():
    fire.Fire(transform)


if __name__ == "__main__":
    main()
