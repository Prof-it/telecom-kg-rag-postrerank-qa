#!/usr/bin/env python3
"""Draw the paper's two data figures from the released results.

  quality_cost.pdf  fact coverage vs. observed generation cost per 1,000 test questions
                    (inputs: results/summary_test-main.csv, results/cost_test-main.csv)
  triple_audit.pdf  manual audit of 100 delivered triple-source pairs by provenance category
                    (input: results/human_validation/triple_audit.csv)

Usage: python analysis/make_figures.py --output figures
Requires matplotlib. Fonts are embedded as TrueType (no Type 3 fonts), as IEEE/EDAS
require; a Times-compatible serif is used when installed, otherwise matplotlib's STIX.
"""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Liberation Serif", "Times New Roman", "Times", "STIXGeneral"],
    "mathtext.fontset": "stix",
    "font.size": 8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.linewidth": 0.6,
})

COLOURS = {"passage": "#666666", "kg": "#257de0", "joint": "#00b894", "control": "#f47230"}

# cond, label, group, matched (filled) or overhead/full (open), label offset (pt) and alignment
POINTS = [
    ("A:-:matched", "A", "passage", True, 0, 6, "center"),
    ("A:-:overhead", "A top-5", "passage", False, -6, 0, "right"),
    ("B:-:-", "B", "passage", True, 6, -3, "left"),
    ("C:t10-h1-g20:matched", "C", "kg", True, -2, -10, "center"),
    ("C:t10-h1-g20:overhead", "C", "kg", False, 0, 6, "center"),
    ("C:t5-h2-g20:matched", r"C$_{\rm sel}$", "kg", True, 2, 6, "center"),
    ("C:t5-h2-g20:overhead", r"C$_{\rm sel}$", "kg", False, 0, -11, "center"),
    ("D:t10-h1-g20:matched", "D", "joint", True, 0, 6, "center"),
    ("RAND:t10-h1-g20:matched", "RAND", "control", True, 6, -3, "left"),
    ("RAND:t10-h1-g20:overhead", "RAND", "control", False, 6, 2, "left"),
    ("UNF:t10-h1-g20:matched", "UNF", "control", True, 0, -11, "center"),
    ("UNF:t10-h1-g20:overhead", "UNF", "control", False, 6, -3, "left"),
]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def quality_cost(out):
    fc = {r["cond"]: 100 * float(r["mean_fact_coverage"]) for r in read(RESULTS / "summary_test-main.csv")}
    usd = {r["cond"]: float(r["generation_usd_per_1000_questions"]) for r in read(RESULTS / "cost_test-main.csv")}
    fig, ax = plt.subplots(figsize=(3.45, 2.35))
    for cond, label, group, matched, dx, dy, ha in POINTS:
        x, y = usd[cond], fc[cond]
        if matched:
            ax.scatter(x, y, s=26, marker="o", color=COLOURS[group], edgecolor="white", linewidth=0.8, zorder=3)
        else:
            ax.scatter(x, y, s=24, marker="s", facecolor="white", edgecolor=COLOURS[group], linewidth=1.3, zorder=3)
        ax.annotate(label, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=6.8)
    ax.set_xlim(15.5, 30.5)
    ax.set_ylim(66, 77)
    ax.set_xlabel("Generation cost (USD per 1,000 questions)")
    ax.set_ylabel("Fact coverage (%)")
    ax.grid(color="#e6e6e6", linewidth=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=2, width=0.6, labelsize=7)
    handles = [Line2D([], [], marker="o", ls="", color=COLOURS[g], markersize=4.5)
               for g in ("passage", "kg", "joint", "control")]
    handles += [Line2D([], [], marker="o", ls="", color="#888888", markersize=4.5),
                Line2D([], [], marker="s", ls="", markerfacecolor="white", markeredgecolor="#888888", markersize=4.5)]
    ax.legend(handles, ["Passage only", "Post-rerank KG", "Joint rerank", "KG controls",
                        "matched / B budget", "overhead / full"],
              ncol=2, loc="upper left", fontsize=6.3, frameon=False,
              handletextpad=0.2, columnspacing=0.8, borderaxespad=0.2)
    plt.tight_layout(pad=0.3)
    fig.savefig(out / "quality_cost.pdf")
    plt.close(fig)


def triple_audit(out):
    by = defaultdict(list)
    for r in read(RESULTS / "human_validation" / "triple_audit.csv"):
        by[r["provenance_stratum"]].append(r)
    order = [("verified_match", "Verified reference-clause\nmatch"),
             ("verified_no_overlap", "Verified provenance,\nno overlap"),
             ("unresolved", "Overlap unknown")]
    size = {s: int(v[0]["stratum_size_unique"]) for s, v in by.items()}
    cats = [("needed", "Needed", "#1f4e9a", "white"),
            ("related", "Related", "#8fb3e6", "black"),
            ("irrelevant", "Irrelevant", "#d4d4d4", "black")]
    fig, ax = plt.subplots(figsize=(3.45, 1.75))
    for i, (stratum, label) in enumerate(order):
        rows = by[stratum]
        n = len(rows)
        counts = Counter(r["useful_for_question"] for r in rows)
        left = 0.0
        for key, _, colour, text_colour in cats:
            width = 100 * counts[key] / n
            ax.barh(i, width, left=left, color=colour, edgecolor="white", linewidth=1.2, height=0.6)
            if width >= 9:
                ax.text(left + width / 2, i, f"{width:.0f}%", ha="center", va="center", color=text_colour, fontsize=7.5)
            elif width > 0:
                ax.text(left + width / 2, i + 0.43, f"{width:.0f}%", ha="center", va="center", color=cats[0][2], fontsize=6.5)
            left += width
        faithful = 100 * sum(r["faithful_to_source"] == "yes" for r in rows) / n
        ax.text(103, i, f"{faithful:.0f}%", ha="left", va="center", fontsize=7.5)
        ax.text(-3, i - 0.12, label, ha="right", va="center", fontsize=7, linespacing=1.0)
        ax.text(-3, i + 0.33, f"n = {n} of {size[stratum]:,}", ha="right", va="center", fontsize=6.3, color="#555555")
    ax.text(103, -0.72, "Faithful", ha="left", va="center", fontsize=7, style="italic")
    ax.set_xlim(0, 100)
    ax.set_ylim(2.6, -0.95)
    ax.set_yticks([])
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0", "25", "50", "75", "100%"], fontsize=7)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="x", length=2, width=0.6)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c, _ in cats]
    ax.legend(handles, [name for _, name, _, _ in cats], ncol=3, loc="upper center",
              bbox_to_anchor=(0.45, -0.17), frameon=False, fontsize=7, handlelength=1, columnspacing=1)
    plt.subplots_adjust(left=0.33, right=0.85, top=0.97, bottom=0.27)
    fig.savefig(out / "triple_audit.pdf")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--output", default="figures", help="output directory (created if missing)")
    out = Path(ap.parse_args().output)
    out.mkdir(parents=True, exist_ok=True)
    quality_cost(out)
    triple_audit(out)
    print(f"Wrote {out / 'quality_cost.pdf'} and {out / 'triple_audit.pdf'}")


if __name__ == "__main__":
    main()
