# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Step 10: judge the judges.   uv run confusion.py  -> results/confusion.md + confusion.png

Positive = meaning kept. The reference is human_kept in results/human.csv; the `labelled_by` column
says who filled it, and every title below is built from that column.
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = Path(__file__).parent / "results"
THRESHOLD = 0.85
CELLS = [("TP", 0, 0, "both: kept", "#d7eedd"), ("FN", 0, 1, "false alarm", "#fbe6d3"),
         ("FP", 1, 0, "broken, but passed", "#f8d0d0"), ("TN", 1, 1, "both: broken", "#e8e8e8")]


def read(name):
    with open(RES / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def count(rows, predict):
    c = {"TP": 0, "FP": 0, "FN": 0, "TN": 0, "fp_ids": []}
    for r in rows:
        truth, guess = r["human_kept"].strip().lower() == "yes", predict(r)
        cell = {(1, 1): "TP", (0, 1): "FP", (1, 0): "FN", (0, 0): "TN"}[truth, guess]
        c[cell] += 1
        if cell == "FP":
            c["fp_ids"].append(f"{r['version']} {r['row']} (cosine {float(r['cosine_sim']):.2f})")
    ratio = lambda a, b: f"{a / b:.3f}" if b else "n/a"
    c["acc"] = ratio(c["TP"] + c["TN"], len(rows))
    c["prec"], c["rec"] = ratio(c["TP"], c["TP"] + c["FP"]), ratio(c["TP"], c["TP"] + c["FN"])
    return c


def both(rows):
    return [("judge agent", count(rows, lambda r: r["meaning_preserved"] == "True")),
            (f"cosine >= {THRESHOLD}", count(rows, lambda r: float(r["cosine_sim"]) >= THRESHOLD))]


def table(pairs):
    keys = ["TP", "FP", "FN", "TN", "acc", "prec", "rec"]
    lines = ["| | " + " | ".join(keys) + " |", "|---|" + "---:|" * len(keys)]
    lines += [f"| {name} | " + " | ".join(str(c[k]) for k in keys) + " |" for name, c in pairs]
    lines += [""] + [f"- **{name}** passed these broken outputs (FP): {', '.join(c['fp_ids']) or 'none'}"
                     for name, c in pairs]
    return "\n".join(lines)


def main():
    scores = {r["id"]: r for r in read("A.csv")}
    key = {r["id"]: r["row_in_A"] for r in read("human_key.csv")}
    sheet = [{**scores[key[r["id"]]], **r, "version": "A", "row": key[r["id"]]} for r in read("human.csv")]
    if any(r["human_kept"].strip().lower() not in ("yes", "no") for r in sheet):
        raise SystemExit("fill human_kept with yes/no in results/human.csv first")
    who = ", ".join(sorted({r["labelled_by"] for r in sheet}))
    is_human = who == "human"
    note = ("The 10-row sheet was labelled by a human, but **not blind**: the labeller had already seen an AI "
            "assistant's suggested labels, and all ten answers match them. The results were already published. "
            "The supplement of 40 loops was labelled by a model, not by a human." if is_human else
            f"**These are not human labels.** They were given by a stand-in model ({who}), blind to every "
            "score. The numbers show how far the judge agrees with another model, not with a person.")
    groups = [(f"The prescribed sheet: {len(sheet)} rows of A.csv (seed 1, 2 per noise condition)", both(sheet))]
    everything = [{**r, "row": r["id"]} for r in read("labels_all.csv")]
    others = ", ".join(sorted({r["labelled_by"] for r in everything}))
    groups.append((f"Supplement: all {len(everything)} loops of A and B, labelled by {others}", both(everything)))
    (RES / "confusion.md").write_text(
        f"# Confusion matrices (positive = meaning kept)\n\n{note}\n\n" +
        "\n\n".join(f"## {title}\n\n{table(pairs)}" for title, pairs in groups) +
        "\n\n`n/a` = division by zero (no row to measure).\n",
        encoding="utf-8")
    fig, axes = plt.subplots(2, 2, figsize=(10, 9), facecolor="white")
    for line, (title, pairs) in zip(axes, groups):
        for ax, (name, c) in zip(line, pairs):
            for cell, y, x, meaning, color in CELLS:
                ax.add_patch(plt.Rectangle((x + .01, 1 - y + .01), .98, .98, color=color))
                ax.text(x + .5, 1.5 - y, f"{cell} = {c[cell]}", ha="center", va="bottom", fontsize=17,
                        color="#191919", fontweight="bold")
                ax.text(x + .5, 1.42 - y, meaning, ha="center", va="top", fontsize=10, color="#666666")
            ax.set(xlim=(0, 2), ylim=(0, 2), xticks=[.5, 1.5], yticks=[1.5, .5])
            ax.set_xticklabels(["says kept", "says broken"])
            ax.set_yticklabels(["label:\nkept", "label:\nbroken"])
            ax.tick_params(length=0, colors="#666666")
            for side in ax.spines.values():
                side.set_visible(False)
            size = c["TP"] + c["FP"] + c["FN"] + c["TN"]
            ax.set_title(f"{name}, n = {size}\naccuracy {c['acc']}, precision {c['prec']}, recall {c['rec']}",
                         fontsize=11, color="#191919", loc="left")
    source = "human labels, not blind" if is_human else f"stand-in labels from {who}, not a human"
    fig.suptitle(f"Judging the judges\nTop: the 10-row sheet, {source}.\n"
                 f"Bottom: all 40 loops, stand-in labels from {others}, not a human.",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color="#191919")
    fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=2.5)
    fig.savefig(RES / "confusion.png", dpi=140)
    print((RES / "confusion.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
