#!/usr/bin/env python3
"""Figures of the manuscript.

    python paper/figures/make_figures.py

Needs matplotlib (paper/figures/requirements.txt); imports nothing from Caterva
and opens no socket. Every plotted number is read from
paper/results/heldout_followup.json (annotator run A), written by
paper/heldout/followup_analyses.py. Writes fig1..fig4 (.pdf) beside this script.

Colour: Caterva is blue in every figure and the filters are greys; marker shape
repeats the policy. In Figure 3 the colours are error classes, with hatching.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

HERE = Path(__file__).resolve().parent
NAMES = {"B2": "Exact filter (B2)", "B3": "Keyword filter (B3)", "B5": "Construct filter (B5)", "C": "Caterva"}
POLICIES = tuple(NAMES)
COL = {"B2": "#595959", "B3": "#595959", "B5": "#595959", "C": "#0072B2"}
MARK = {"B2": "D", "B3": "s", "B5": "^", "C": "o"}
CLASSES = (("variant", "protein variant", "#7570B3", ""), ("tagged", "tagged or fused", "#E6AB02", "////"),
           ("altered", "altered preparation or assay", "#1B9E77", "...."))
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"], "font.size": 7,
    "axes.labelsize": 7, "axes.titlesize": 7.5, "xtick.labelsize": 6.5, "ytick.labelsize": 7,
    "legend.fontsize": 6.5, "legend.frameon": False, "axes.linewidth": 0.6,
    "xtick.direction": "in", "ytick.direction": "in", "hatch.linewidth": 0.5,
    "pdf.fonttype": 42, "figure.constrained_layout.use": True,
})
MM = 1 / 25.4


def save(fig, name):
    fig.savefig(HERE / f"{name}.pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def fig1():
    fig, ax = plt.subplots(figsize=(160 * MM, 118 * MM))
    ax.set_xlim(0, 165); ax.set_ylim(0, 121); ax.axis("off")

    def box(x, y, w, h, text, face="white"):
        ax.add_patch(Rectangle((x, y), w, h, fc=face, ec="black", lw=0.7))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=7.2 if "$" in text else 6.6, linespacing=1.25)

    def arrow(a, b):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=7, lw=0.7, color="black",
                                     shrinkA=0, shrinkB=0))

    def word(x, y, text, ha="left"):
        ax.text(x, y, text, fontsize=6, ha=ha, va="center")

    grey, refuse, answer = "#EEEEEE", "#FBE3D3", "#DCEBF5"
    left, w, h, rx, rw = 1, 76, 11, 99, 62
    x = left + w / 2
    box(left, 109, w, h, "Query: EC number, organism, compound,\nquantity ($K_m$, $k_{cat}$ or $K_i$)", grey)
    box(left, 91, w, h, "BRENDA rows of that quantity, organism and\ncompound; rows with a predicted value are dropped")
    box(left, 73, w, h, "Remove rows whose commentary names\na mutant or an isozyme")
    box(left, 55, w, h, "Set aside values outside the plausible range")
    box(left, 37, w, h, "Order the rest by preference\n(Table S1)")
    box(left, 19, w, h, "Take the median row (a real row, not an average)")
    box(left, 1, w, h, "ANSWER: value, unit, organism, reference,\ncommentary, reason for the choice, log", answer)
    for top in (109, 91, 73, 55, 37, 19):
        arrow((x, top), (x, top - 7))
    word(x + 2, 87.5, "rows found"); word(x + 2, 69.5, "some left"); word(x + 2, 51.5, "some left")
    box(rx, 91, rw, h, "Rows of the same compound\nin any organism?")
    arrow((left + w, 96.5), (rx, 96.5)); word(88, 98.6, "no row", "center")
    box(rx, 73, rw, h, "REFUSE cross_species_withheld\n(names the organisms that have data)", refuse)
    arrow((rx + 16, 91), (rx + 16, 84)); word(rx + 18, 87.5, "yes, not opted in")
    box(rx, 55, rw, h, "REFUSE variant_withheld", refuse)
    ax.plot([left + w, 82, 82], [76, 76, 60.5], color="black", lw=0.7)
    arrow((82, 60.5), (rx, 60.5)); word(90.5, 62.6, "none left", "center")
    box(rx, 37, rw, h, "REFUSE implausible_withheld", refuse)
    ax.plot([left + w, 82, 82], [57.5, 57.5, 42.5], color="black", lw=0.7)
    arrow((82, 42.5), (rx, 42.5)); word(90.5, 44.6, "none left", "center")
    box(rx, 19, rw, h, "REFUSE not_found, or candidate papers\nwith no number extracted", refuse)
    ax.plot([rx + rw, 164.3, 164.3], [96.5, 96.5, 24.5], color="black", lw=0.7)
    arrow((164.3, 24.5), (rx + rw, 24.5)); word(163, 87.5, "no", "right")
    save(fig, "fig1_resolver")


def dot(ax, y, r, policy, filled, scale=1.0):
    lo, hi = r["cluster_bootstrap_95"]
    ax.plot([lo, hi], [y, y], color=COL[policy], lw=1.4, solid_capstyle="butt", zorder=2)
    ax.plot(r.get("percent", r.get("points")), y, MARK[policy], ms=5, zorder=3,
            mfc=COL[policy] if filled else "white", mec=COL[policy], mew=1.0)


def fig2(A):
    fig, axes = plt.subplots(1, 3, figsize=(160 * MM, 60 * MM), width_ratios=(1.15, 1, 1))
    for ax, key in ((axes[0], "error"), (axes[1], "coverage")):
        for i, p in enumerate(POLICIES):
            dot(ax, -i + 0.16, A["answerable"]["policies"][p][key], p, True)
            dot(ax, -i - 0.16, A["several_rows"]["policies"][p][key], p, False)
        ax.set_ylim(-3.6, 0.6)
    axes[0].set_yticks([0, -1, -2, -3], [NAMES[p] for p in POLICIES])
    axes[1].set_yticks([0, -1, -2, -3], [])
    axes[0].set_xlim(0, 50); axes[0].set_xticks(range(0, 51, 10))
    axes[1].set_xlim(50, 101.5); axes[1].set_xticks(range(50, 101, 10))
    axes[0].set_xlabel("Attribution error, % of answers")
    axes[1].set_xlabel("Coverage, % of queries\nwith a usable row")
    pairs = (("B3 minus B2", "B3", "B3 - B2"), ("C minus B2", "C", "Caterva - B2"), ("C minus B3", "C", "Caterva - B3"))
    for i, (key, p, _) in enumerate(pairs):
        dot(axes[2], -i, A["answerable"]["paired"][key]["error_difference"], p, True)
    axes[2].axvline(0, color="0.55", lw=0.7, ls="--", zorder=1)
    axes[2].set_ylim(-2.6, 0.6); axes[2].set_xlim(-11, 3); axes[2].set_xticks([-10, -5, 0])
    axes[2].set_yticks([0, -1, -2], [t.replace("-", "\u2212") for _, _, t in pairs])
    axes[2].set_xlabel("Paired difference in error,\npercentage points")
    for ax, tag in zip(axes, "ABC"):
        ax.tick_params(axis="y", length=0)
        ax.set_title(tag, loc="left", fontweight="bold", fontsize=8)
    handles = [plt.Line2D([], [], marker="o", ls="", mfc=f, mec="0.3", mew=1.0, ms=5) for f in ("0.3", "white")]
    fig.legend(handles, ["all answerable queries", "queries with several matching rows (A, B)"],
               loc="outside upper center", ncol=2)
    save(fig, "fig2_error_coverage")


def fig3(A):
    fig, ax = plt.subplots(figsize=(120 * MM, 48 * MM))
    for i, p in enumerate(POLICIES):
        x, block = 0, A["answerable"]["policies"][p]
        for key, _, face, hatch in CLASSES:
            n = block["classes"][key]
            if n:
                ax.barh(-i, n, left=x, height=0.62, fc=face, hatch=hatch, ec="black", lw=0.5)
            x += n
        assert x == block["error"]["k"], p      # one class each; C's wrong compound is also tagged
    ax.set_yticks([0, -1, -2, -3], [NAMES[p] for p in POLICIES])
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 45); ax.set_xlabel("Wrongly attributed answers (of 382 answerable queries)")
    fig.legend([Rectangle((0, 0), 1, 1, fc=f, hatch=t, ec="black", lw=0.5) for _, _, f, t in CLASSES],
               [n for _, n, _, _ in CLASSES], loc="outside upper center", ncol=3, handlelength=1.6)
    save(fig, "fig3_classes")


def fig4(A):
    keys = ("B2_errors", "B3_errors", "C_errors", "B3_refused", "C_refused")
    per = {ec: r for ec, r in A["per_enzyme"].items() if any(r[k] for k in keys)}
    short = {"1.2.1.103": "carrier-protein aminoadipate reductase", "1.3.1.124": "2,4-dienoyl-CoA reductase",
             "1.1.1.200": "aldose-6-phosphate reductase", "1.1.1.286": "(homo)isocitrate dehydrogenase",
             "3.5.4.38": "ssDNA cytosine deaminase", "7.1.2.1": "P-type proton ATPase",
             "7.2.2.13": "Na/K ATPase", "1.3.1.3": "oxosteroid 5\u03b2-reductase"}
    order = sorted(per, key=lambda ec: (per[ec]["B2_errors"], per[ec]["B3_errors"], per[ec]["C_errors"], ec))
    fig, axes = plt.subplots(1, 5, figsize=(160 * MM, 100 * MM), sharey=True, sharex=True)
    titles = ("B2 errors", "B3 errors", "Caterva errors", "B3 refusals", "Caterva refusals")
    for ax, key, title in zip(axes, keys, titles):
        face, hatch = (COL["C"] if key[0] == "C" else COL["B2"]), ""
        if key.endswith("refused"):
            face, hatch = "white", "xxxx"
        ax.barh(range(len(order)), [per[ec]["queries"] for ec in order], height=0.72, fc="0.92", ec="0.6", lw=0.4)
        some = [(i, per[ec][key]) for i, ec in enumerate(order) if per[ec][key]]
        ax.barh([i for i, _ in some], [n for _, n in some], height=0.72, fc=face, hatch=hatch, ec="black", lw=0.5)
        ax.set_title(title, fontsize=6.5); ax.set_xlim(0, 15.5); ax.set_xticks([0, 5, 10, 15]); ax.tick_params(axis="y", length=0)
    fig.supxlabel("Answerable queries", fontsize=7)
    axes[0].set_yticks(range(len(order)), [f"{short.get(ec, per[ec]['name'])} ({ec})" for ec in order], fontsize=6)
    axes[0].set_ylim(-0.6, len(order) - 0.4)
    save(fig, "fig4_per_enzyme")


def main():
    data = json.loads((HERE.parent / "results" / "heldout_followup.json").read_text(encoding="utf-8"))
    A = data["annotators"]["A"]
    fig1(); fig2(A); fig3(A); fig4(A)
    print("wrote fig1..fig4")


if __name__ == "__main__":
    main()
