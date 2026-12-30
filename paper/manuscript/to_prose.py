#!/usr/bin/env python3
"""Turn `main.tex` into prose a person can edit in a word processor.

WHY THIS EXISTS, AND WHAT IT IS NOT

The LaTeX source is the manuscript. This script makes a SECOND, lesser copy of
it for one purpose: so that wording can be edited somewhere comfortable (a
Google Doc, Word, anything) and the edits carried back into `main.tex` by hand.
It is not a round trip. Nothing reads the prose back. If the two ever disagree,
`main.tex` is right, because `make_numbers.py` checks `main.tex` against the
source JSON and cannot check prose.

WHAT IS LOST ON THE WAY, DELIBERATELY

  tables      become tab-separated text under their caption, so the numbers are
              readable and editable but the column rules are gone
  figures     become a line naming the image file, then the caption
  maths       Km, kcat and Ki are spelled out; there is no other maths
  citations   \\citep{Key} becomes (Author, Year) read from `references.bib`,
              and \\citet{Key} becomes Author (Year); the bibliography becomes a
              plain list
  code bits   \\src{...} loses its monospace and keeps its text

Every one of those is a thing a word processor cannot hold, so the loss is the
point rather than a bug. The numbers, the sentences and the order are kept
exactly.

Usage:
    python to_prose.py                 # writes main_prose.md
    python to_prose.py --stdout        # writes to standard output
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
BIB = HERE.parent / "references.bib"


#: LaTeX accent macros, so that S\\'{a}nchez reads Sanchez and not S'anchez. The
#: plain letter is used rather than the accented one: a word processor accepts
#: either, and an author name is carried back from the .bib file anyway.
ACCENTS = {"'": "", "`": "", '"': "", "^": "", "~": "", "=": "", ".": "", "c": "", "v": "", "u": "", "H": ""}


def drop_accents(s: str) -> str:
    """\\'{a} and \\'a both become a."""
    s = re.sub(r"\\([`'\"^~=.cvuH])\{(\w)\}", r"\2", s)
    s = re.sub(r"\\([`'\"^~=.])(\w)", r"\2", s)
    s = s.replace(r"\ss", "ss").replace(r"\o", "o").replace(r"\aa", "a")
    return s


def bib_entries(text: str) -> dict:
    """key -> (first author surname, year), for rendering citations as prose."""
    out = {}
    for block in re.findall(r"@\w+\{([^,]+),(.*?)\n\}", text, re.S):
        key, body = block[0].strip(), block[1]
        year = re.search(r"\byear\s*=\s*[{\"]?(\d{4})", body)
        author = re.search(r"\bauthor\s*=\s*\{(.+?)\}\s*,\s*\n", body, re.S)
        name = "Anon"
        if author:
            first = author.group(1).split(" and ")[0].strip()
            # "Surname, Given" or "Given Surname"
            name = first.split(",")[0].strip() if "," in first else first.split()[-1]
            name = re.sub(r"[{}]", "", drop_accents(name))
        n_auth = len(author.group(1).split(" and ")) if author else 1
        if n_auth > 1:
            name += " et al."
        out[key] = (name, year.group(1) if year else "n.d.")
    return out


def cite(keys: str, refs: dict, textual: bool) -> str:
    parts = []
    for key in (k.strip() for k in keys.split(",")):
        name, year = refs.get(key, (key, "n.d."))
        parts.append(f"{name} ({year})" if textual else f"{name}, {year}")
    joined = "; ".join(parts)
    return joined if textual else f"({joined})"


def strip_inline(s: str, refs: dict) -> str:
    """Resolve the inline markup, leaving readable text."""
    s = drop_accents(s)
    # \noindent\textbf{Background.} has no space in it, so a later sweep for
    # leftover macros would match \noindentBackground and eat the word. Spacing
    # the layout commands out first is what stops that. Found by reading the
    # converted abstract, which began with a bare full stop.
    s = re.sub(r"\\(noindent|centering|raggedright|small|footnotesize|normalsize|clearpage|newpage)\b",
               " ", s)
    s = re.sub(r"\\citep\{([^}]*)\}", lambda m: cite(m.group(1), refs, False), s)
    s = re.sub(r"\\citet\{([^}]*)\}", lambda m: cite(m.group(1), refs, True), s)
    s = re.sub(r"\\cite\{([^}]*)\}", lambda m: cite(m.group(1), refs, False), s)
    s = s.replace(r"\Km{}", "Km").replace(r"\Km", "Km")
    s = s.replace(r"\kcat{}", "kcat").replace(r"\kcat", "kcat")
    s = s.replace(r"\Ki{}", "Ki").replace(r"\Ki", "Ki")
    s = re.sub(r"\\src\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\(?:textbf|textit|emph|texttt)\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\(?:ref|label|eqref)\{([^}]*)\}", lambda m: _ref(m.group(1)), s)
    s = re.sub(r"\\footnote\{([^{}]*)\}", r" [note: \1]", s)
    s = s.replace(r"\%", "%").replace(r"\&", "&").replace(r"\$", "$")
    s = s.replace(r"\_", "_").replace(r"\#", "#")
    s = s.replace("~", " ").replace("---", "\u2014").replace("--", "\u2013")
    s = s.replace(r"\,", " ").replace(r"\ ", " ").replace(r"\\", "")
    s = re.sub(r"``|''", '"', s)
    s = re.sub(r"\$([^$]*)\$", r"\1", s)
    s = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", "", s)   # any macro left over
    s = s.replace("{", "").replace("}", "")
    return re.sub(r"[ \t]{2,}", " ", s).strip()


#: Labels become the number the PDF prints, so a reader of the prose and a
#: reader of the PDF are looking at the same table.
NUMBERS = {}


def _ref(label: str) -> str:
    return NUMBERS.get(label, label.split(":")[-1])


def build_numbers(body: str) -> None:
    """Walk the document once and number the floats as LaTeX would."""
    table = fig = sec = 0
    supplement = False
    for line in body.splitlines():
        if r"\appendix" in line or "Supplementary" in line and r"\section" in line:
            supplement = True
        if m := re.search(r"\\label\{(tab:[^}]*)\}", line):
            table += 1
            NUMBERS[m.group(1)] = f"{'S' if supplement else ''}{table}"
        if m := re.search(r"\\label\{(fig:[^}]*)\}", line):
            fig += 1
            NUMBERS[m.group(1)] = f"{'S' if supplement else ''}{fig}"
        if m := re.search(r"\\label\{(sec:[^}]*)\}", line):
            NUMBERS[m.group(1)] = str(sec)
        if re.match(r"\\section\{", line):
            sec += 1


def balanced(s: str, start: int) -> int:
    """Index just past the brace group that starts at s[start] == '{'."""
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    return len(s)


def tabular_body(block: str) -> str:
    """The rows of the first tabular in a float, column spec and all.

    A column spec is itself brace-delimited and can hold braces of its own
    (@{}lccccc@{} is the usual one here), so a regex for the spec stops at the
    wrong place and returns nothing. Walking the braces is what makes the table
    bodies come out at all: the first version of this file silently produced
    captions with no numbers under them.
    """
    m = re.search(r"\\begin\{(tabular|tabularx|longtable)\}", block)
    if not m:
        return ""
    i = m.end()
    if block[i:i + 1] == "[":                      # optional [t] placement
        i = block.index("]", i) + 1
    if block[i:i + 1] == "{":                      # tabularx width
        i = balanced(block, i)
    if block[i:i + 1] == "{":                      # the column spec
        i = balanced(block, i)
    end = block.find(r"\end{" + m.group(1) + "}", i)
    return block[i:end if end != -1 else len(block)]


def table_rows(block: str, refs: dict) -> list:
    """A tabular body as rows of cells, rules dropped."""
    rows = []
    for raw in re.split(r"\\\\", block):
        raw = re.sub(r"\\(?:hline|toprule|midrule|bottomrule|addlinespace)\b", "", raw)
        raw = re.sub(r"\\cmidrule(\([^)]*\))?\{[^}]*\}", "", raw)
        raw = re.sub(r"\\multicolumn\{\d+\}\{[^}]*\}\{([^{}]*)\}", r"\1", raw)
        cells = [strip_inline(c, refs) for c in raw.split("&")]
        if any(c for c in cells):
            rows.append(cells)
    return rows


def convert(tex: str, refs: dict) -> str:
    body = tex[tex.index(r"\begin{document}"):]
    build_numbers(body)
    out, i = [], 0
    lines = body.splitlines()
    while i < len(lines):
        line = lines[i]
        s = line.strip()

        if s.startswith("%") or not s:
            if out and out[-1] != "":
                out.append("")
            i += 1
            continue

        if m := re.match(r"\\(sub)*section\*?\{(.*)\}", s):
            depth = 2 + s.count("\\subsection") + 2 * s.count("\\subsubsection")
            out += ["", "#" * min(depth, 4) + " " + strip_inline(m.group(2), refs), ""]
            i += 1
            continue

        if m := re.match(r"\\paragraph\{(.*?)\}(.*)", s):
            rest = strip_inline(m.group(2), refs)
            out += ["", f"**{strip_inline(m.group(1), refs)}** {rest}".strip()]
            i += 1
            continue

        if m := re.match(r"\\title\{(.*)\}", s):
            out += ["# " + strip_inline(m.group(1), refs), ""]
            i += 1
            continue

        if m := re.match(r"\\author\{(.*)", s):
            out += [strip_inline(m.group(1), refs), ""]
            i += 1
            continue

        if s.startswith(r"\begin{abstract}"):
            j = next(k for k in range(i, len(lines)) if r"\end{abstract}" in lines[k])
            out += ["## Abstract", ""]
            out += [strip_inline(" ".join(lines[i + 1:j]), refs), ""]
            i = j + 1
            continue

        if s.startswith(r"\begin{itemize}") or s.startswith(r"\begin{enumerate}"):
            end = r"\end{itemize}" if "itemize" in s else r"\end{enumerate}"
            j = next(k for k in range(i, len(lines)) if end in lines[k])
            chunk = " ".join(lines[i + 1:j])
            for item in chunk.split(r"\item")[1:]:
                text = strip_inline(item, refs)
                if text:
                    out.append(f"- {text}")
            out.append("")
            i = j + 1
            continue

        if s.startswith(r"\begin{verbatim}"):
            j = next(k for k in range(i, len(lines)) if r"\end{verbatim}" in lines[k])
            out += ["```"] + lines[i + 1:j] + ["```", ""]
            i = j + 1
            continue

        if s.startswith(r"\begin{quote}"):
            j = next(k for k in range(i, len(lines)) if r"\end{quote}" in lines[k])
            out += ["> " + strip_inline(" ".join(lines[i + 1:j]), refs), ""]
            i = j + 1
            continue

        if re.match(r"\\begin\{(table|figure|longtable)\*?\}", s):
            env = re.match(r"\\begin\{(\w+)", s).group(1)
            j = i
            depth = 0
            while j < len(lines):
                depth += len(re.findall(r"\\begin\{" + env, lines[j]))
                depth -= len(re.findall(r"\\end\{" + env, lines[j]))
                if depth == 0 and j > i:
                    break
                j += 1
            out += float_to_text("\n".join(lines[i:j + 1]), env, refs)
            i = j + 1
            continue

        if s.startswith("\\") and re.match(r"\\[a-zA-Z]+\*?(\{|\[|$)", s) and not re.match(
                r"\\(noindent|textbf|textit|emph|src|Km|kcat|Ki|cite)", s):
            i += 1          # a preamble-ish or layout command: drop it
            continue

        # Ordinary prose: join to the end of the paragraph.
        para = []
        while i < len(lines) and lines[i].strip() and not lines[i].lstrip().startswith("\\begin") \
                and not re.match(r"\s*\\(sub)*section|\s*\\paragraph|\s*%", lines[i]):
            para.append(lines[i])
            i += 1
        text = strip_inline(" ".join(para), refs)
        if text:
            out.append(text)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"


def float_to_text(block: str, env: str, refs: dict) -> list:
    """A table or figure as a caption plus readable contents."""
    label = (re.search(r"\\label\{([^}]*)\}", block) or [None, ""])[1] if \
        re.search(r"\\label\{([^}]*)\}", block) else ""
    num = NUMBERS.get(label, "?")
    cap = re.search(r"\\caption\{(.*?)\}\s*(?:\\label|\n\s*\\end|\\\\)", block, re.S)
    if not cap:       # a caption with nested braces: take to the last brace on its lines
        cap = re.search(r"\\caption\{(.*)\n", block, re.S)
    caption = strip_inline(cap.group(1), refs) if cap else ""
    kind = "Figure" if env == "figure" else "Table"
    out = ["", f"**{kind} {num}.** {caption}", ""]
    if env == "figure":
        if img := re.search(r"\\includegraphics(\[[^\]]*\])?\{([^}]*)\}", block):
            out += [f"[figure image: {img.group(2)} — not reproduced in this prose copy]", ""]
        return out
    body = tabular_body(block) if env != "longtable" or r"\begin{longtable}" in block \
        else block
    rows = table_rows(body, refs)
    if rows:
        # Markdown pipe tables, not tab-separated text: Google Docs and Word
        # both turn these into real tables, which is what makes the numbers
        # editable cell by cell rather than as one run of text.
        width = max(len(r) for r in rows)
        pad = [r + [""] * (width - len(r)) for r in rows]
        pad = [[c.replace("|", r"\|") for c in r] for r in pad]
        out.append("| " + " | ".join(pad[0]) + " |")
        out.append("|" + "---|" * width)
        for r in pad[1:]:
            out.append("| " + " | ".join(r) + " |")
        out.append("")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stdout", action="store_true", help="write to standard output")
    ap.add_argument("--out", default="main_prose.md")
    args = ap.parse_args()
    refs = bib_entries(BIB.read_text(encoding="utf-8"))
    prose = convert((HERE / "main.tex").read_text(encoding="utf-8"), refs)
    header = (
        "<!-- Generated from main.tex by to_prose.py. The LaTeX source is the\n"
        "     manuscript; this copy exists so wording can be edited comfortably and\n"
        "     carried back by hand. Tables are tab-separated, figures are named but\n"
        "     not reproduced, and no number here is checked by make_numbers.py. -->\n\n")
    if args.stdout:
        sys.stdout.write(prose)
    else:
        (HERE / args.out).write_text(header + prose, encoding="utf-8")
        print(f"{args.out}: {len(prose.splitlines())} lines, "
              f"{len(prose.split())} words, {len(NUMBERS)} floats numbered")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
