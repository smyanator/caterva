#!/usr/bin/env python3
"""Independent reader of the kinetic tables of a stored BRENDA enzyme page.

Written on 2026-12-24 (UTC), AFTER the held-out results were seen, because the
audit (paper/heldout/AUDIT.md, check 2) found that the benchmark's candidate
queries had been enumerated from the rows Caterva's parser yields and not from
the page. This module imports nothing from Caterva (no `caterva`, no `Tests/`):
only the standard library and BeautifulSoup. It is the "page" side of every
page-versus-parser comparison in paper/heldout/.

How a table is read
-------------------
1. The table is found the way a reader of the page finds it: the navigation
   link whose text is the table's name ("KM Values", "Turnover Numbers",
   "Ki Values") has href "javascript:showTable('tabN')"; the table is the
   element with id "tabN".
2. Its rows are the elements with ids "tabNrK" (a row shown on the page) and
   "tabNrKsrJ" (a row behind a collapsed "n entries" summary line), taken in
   document order. The header line ("tabN_head") is not a row.
3. A row "tabNrK" whose third cell is the link that unfolds hidden rows
   ("n entries") is BRENDA's summary line of the rows "tabNrKsrJ"; it repeats
   them as a value range and is not a measurement. It is counted
   (`summary_lines`) and skipped.
4. Every other row is a page row. Its cells, by position, are
       value | compound | organism | UniProt | commentary | reference
   read as the cell's text with runs of white space collapsed to one space.
   Nothing is inferred from the shape of a cell: the organism is whatever the
   third cell says.
5. `value_kind` is "number" (the value cell is one decimal number), "range"
   ("a - b"), "additional information" (BRENDA's placeholder for a row whose
   value is given only in the commentary) or "other".

Page order is the order of step 2. `index` is the 0-based position of the row
among the page rows of that table; a page row is written "<ec>:<q>:p<index>".
"""
from __future__ import annotations

import gzip
import re
from pathlib import Path

from bs4 import BeautifulSoup

TABLE_LABELS = {"km": "KM Values", "kcat": "Turnover Numbers", "ki": "Ki Values"}
UNITS = {"km": "mM", "kcat": "1/s", "ki": "mM"}

_SHOW_TABLE = re.compile(r"showTable\(\s*'([^']+)'\s*\)")
_NUMBER = re.compile(r"^\d+(?:\.\d*)?(?:[eE][-+]?\d+)?$|^\.\d+$")
_RANGE = re.compile(r"^(\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)\s*-\s*(\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)$")
_ENTRIES = re.compile(r"^\d+\s+entr(?:y|ies)$")


def squash(text) -> str:
    """White space collapsed, ends trimmed; no other change."""
    return " ".join(str(text if text is not None else "").split())


def norm(text) -> str:
    """Comparison key: white space collapsed, lower case."""
    return squash(text).lower()


def read_page(path: Path) -> str:
    """The stored page as text (UTF-8, undecodable bytes replaced)."""
    return gzip.decompress(Path(path).read_bytes()).decode("utf-8", "replace")


def find_table(soup: BeautifulSoup, label: str):
    for link in soup.find_all("a", href=True):
        if squash(link.get_text()).lower() != label.lower():
            continue
        found = _SHOW_TABLE.search(str(link["href"]))
        if not found:
            continue
        table = soup.find(id=found.group(1))
        if table is not None:
            return table
    return None


def value_kind(cell: str) -> str:
    if _NUMBER.match(cell):
        return "number"
    if _RANGE.match(cell):
        return "range"
    if cell.lower() == "additional information":
        return "additional information"
    return "other"


def read_table(soup: BeautifulSoup, quantity: str) -> dict:
    """{"present": bool, "rows": [page row, ...], "summary_lines": n,
    "short_rows": n} for one quantity ("km", "kcat", "ki")."""
    table = find_table(soup, TABLE_LABELS[quantity])
    out = {"present": table is not None, "rows": [], "summary_lines": 0, "short_rows": 0}
    if table is None:
        return out
    tab_id = table.get("id")
    row_id = re.compile(r"^" + re.escape(tab_id) + r"r\d+(?:sr\d+)?$")
    for element in table.find_all(id=row_id):
        cells = [squash(c.get_text()) for c in element.find_all("div", class_="cell")]
        html_id = element.get("id")
        if len(cells) >= 3 and "sr" not in html_id[len(tab_id):] and _ENTRIES.match(cells[2]):
            out["summary_lines"] += 1
            continue
        if len(cells) < 6:
            out["short_rows"] += 1
            continue
        value = cells[0]
        kind = value_kind(value)
        out["rows"].append({
            "index": len(out["rows"]),
            "html_id": html_id,
            "value_text": value,
            "value_kind": kind,
            "has_value": kind in ("number", "range"),
            "compound": cells[1],
            "organism": cells[2],
            "uniprot": "" if cells[3] == "-" else cells[3],
            "commentary": "" if cells[4] == "-" else cells[4],
            "reference": cells[5],
        })
    return out


def read_tables(html: str) -> dict:
    """{quantity: read_table(...)} for the three quantities of one page."""
    soup = BeautifulSoup(html, "lxml")
    return {q: read_table(soup, q) for q in TABLE_LABELS}


def value_number(row: dict):
    """The number a value cell carries: itself, or the lower bound of a range
    (the number the page prints first; never a midpoint). None otherwise."""
    if row["value_kind"] == "number":
        return float(row["value_text"])
    if row["value_kind"] == "range":
        return float(_RANGE.match(row["value_text"]).group(1))
    return None


def value_range(row: dict):
    if row["value_kind"] != "range":
        return None
    found = _RANGE.match(row["value_text"])
    return float(found.group(1)), float(found.group(2))
