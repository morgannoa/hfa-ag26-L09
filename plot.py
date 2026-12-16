# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Step 9: quality against noise.   uv run plot.py [--version A]  -> results/noise-A.png"""
import argparse
import csv
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
SERIES = [("cosine_sim", "cosine_sim", "#257de0", 1), ("levenshtein_sim", "levenshtein_sim", "#f47230", 1),
          ("judge_score", "judge_score / 5", "#00b894", 5)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", default="A")
    version = ap.parse_args().version
    with open(ROOT / "results" / f"{version}.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    n_texts = len({r["text"] for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=True, facecolor="white")
    for ax, kind in zip(axes, ("char", "word")):
        for column, label, color, scale in SERIES:
            points = []
            for level in (0.0, 0.2, 0.4):
                group = [r for r in rows if float(r["level"]) == level and r["noise"] in (kind, "none")]
                points.append(mean(float(r[column]) / scale for r in group))
            ax.plot([0, 20, 40], points, color=color, lw=2, marker="o", ms=8, mec="white", mew=2,
                    label=label, solid_capstyle="round", zorder=3)
            print(f"{version} {kind:<5}{label:<17}" + "  ".join(f"{p:.2f}" for p in points))
        ax.axhline(0.85, color=MUTED, lw=1.5, dashes=(6, 4), zorder=2)
        ax.text(40, 0.865, "cosine pass threshold 0.85", color=MUTED, fontsize=9, ha="right", va="bottom")
        ax.set_title(f"{'Letter' if kind == 'char' else 'Word'} noise", color=INK, fontsize=12, loc="left")
        ax.set_xticks([0, 20, 40], ["0%", "20%", "40%"])
        ax.set_xlabel("Noise level (share of letters or words damaged)", color=MUTED)
        ax.set_ylim(0, 1)
        ax.grid(axis="y", color=GRID, lw=1)
        ax.tick_params(colors=MUTED, length=0)
        for side in ax.spines.values():
            side.set_visible(False)
    axes[0].set_ylabel(f"Score, 0 to 1 (mean of {n_texts} texts)", color=MUTED)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(0.985, 0.975), ncol=3, frameon=False,
               labelcolor=INK)
    fig.suptitle(f"Translation loop quality vs. noise, version {version}", x=0.065, y=0.96, ha="left",
                 color=INK, fontsize=14, fontweight="bold")
    fig.text(0.065, 0.015, "judge_score / 5 cannot go below 0.2, because the judge's scale starts at 1.",
             color=MUTED, fontsize=9)
    fig.tight_layout(rect=(0.01, 0.04, 1, 0.92))
    fig.savefig(ROOT / "results" / f"noise-{version}.png", dpi=150)


if __name__ == "__main__":
    main()
