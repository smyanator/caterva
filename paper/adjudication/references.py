#!/usr/bin/env python3
"""The bibliography of a stored BRENDA page, by reference id.

WHY THIS IS SEPARATE FROM page_reader.py

`page_reader.py` reads the kinetic tables and returns each row's `reference`
cell, which holds only BRENDA's internal reference id ("285690"). That id is
useless to a person: it names no paper. The page also carries, further down, a
References table whose columns are

    REF. | AUTHORS | TITLE | JOURNAL | VOL. | PAGES | YEAR | ORGANISM (UNIPROT) | PUBMED ID | SOURCE

so every row CAN be turned into a citation and, usually, a PubMed link without
fetching anything. This module does that and nothing else. It matters because
the whole adjudication rests on reading the paper a row came from, and until
this existed the packet could only say "look it up".

The References table has no `showTable` navigation link of its own, so it
cannot be found the way `page_reader.find_table` finds the kinetic tables. It
is found here by its header cells instead.

Reads stored pages only. Fetches nothing.
"""
from __future__ import annotations

import gzip
import pathlib
import re

from bs4 import BeautifulSoup

#: The header cells of the References table, lower-cased, in order. Used to
#: recognise the table rather than trusting an id: BRENDA's table ids are not
#: stable between enzymes (tab30 on one page need not be references on another).
HEADER = ("ref.", "authors", "title", "journal", "vol.", "pages", "year")

#: Column positions within a reference row, by name.
COLUMNS = ("ref", "authors", "title", "journal", "volume", "pages", "year",
           "organism", "pubmed", "source")

PUBMED_URL = "https://pubmed.ncbi.nlm.nih.gov/{}/"
BRENDA_URL = "https://www.brenda-enzymes.org/enzyme.php?ecno={}"


def squash(text: str) -> str:
    return " ".join(str(text or "").split())


def find_references_table(soup: BeautifulSoup):
    """The References table, or None. Recognised by its header, not its id."""
    for head in soup.find_all("div", id=re.compile(r"^tab\d+_head$")):
        cells = [squash(c.get_text()).lower() for c in head.find_all("div", class_="cell")]
        if len(cells) >= len(HEADER) and tuple(cells[:len(HEADER)]) == HEADER:
            return soup.find("div", id=head.get("id")[: -len("_head")])
    # Some pages render the header inside the table rather than as a sibling.
    for table in soup.find_all("div", id=re.compile(r"^tab\d+$")):
        text = squash(table.get_text(" ")).lower()
        if text.startswith("ref. authors title journal"):
            return table
    return None


def read_references(html: str) -> dict:
    """{reference id: {authors, title, journal, volume, pages, year, pubmed}}.

    A page with no References table gives {}; that is reported, never guessed.
    """
    soup = BeautifulSoup(html, "lxml")
    table = find_references_table(soup)
    if table is None:
        return {}
    out = {}
    tab_id = table.get("id")
    row_id = re.compile(r"^" + re.escape(tab_id) + r"r\d+(?:sr\d+)?$")
    for element in table.find_all("div", id=row_id):
        cells = [squash(c.get_text(" ")) for c in element.find_all("div", class_="cell")]
        if len(cells) < len(HEADER) or not re.fullmatch(r"\d+", cells[0]):
            continue
        entry = dict(zip(COLUMNS, cells + [""] * (len(COLUMNS) - len(cells))))
        ref = entry.pop("ref")
        # The PubMed cell is a bare id, "-", or empty.
        pmid = entry.get("pubmed", "")
        entry["pubmed"] = pmid if re.fullmatch(r"\d+", pmid) else ""
        entry["pubmed_url"] = PUBMED_URL.format(entry["pubmed"]) if entry["pubmed"] else ""
        out.setdefault(ref, entry)          # first wins; the table repeats rows
    return out


def read_page_references(path: pathlib.Path) -> dict:
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", errors="replace") as fh:
        return read_references(fh.read())


def citation(entry: dict) -> str:
    """One line a person can search for, from whatever fields are present."""
    if not entry:
        return ""
    bits = [b for b in (entry.get("authors", ""), entry.get("title", "")) if b]
    tail = " ".join(b for b in (entry.get("journal", ""), entry.get("volume", ""),
                                entry.get("pages", ""), entry.get("year", "")) if b and b != "-")
    if tail:
        bits.append(tail)
    return " ".join(bits)


if __name__ == "__main__":
    import sys
    for arg in sys.argv[1:]:
        refs = read_page_references(pathlib.Path(arg))
        print(f"{arg}: {len(refs)} references, "
              f"{sum(1 for r in refs.values() if r['pubmed'])} with a PubMed id")
