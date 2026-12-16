# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Stand-in for the human labeller of step 10. These are NOT human labels.

Fills human_kept in results/human.csv with a blind model labeller and writes who did it in the
`labelled_by` column. One fresh `claude -p` per row. The labeller (opus) is neither the judge (sonnet)
nor the translators (haiku), and it never sees a score, a metric, the noise level or the judge's rubric.

This was the first pass. results/human.csv has since been relabelled by a person (labelled_by = human);
the model's answers for the same rows are kept in evidence/step10-labels.txt and results/labels_all.csv.
"""
import csv
import re
from concurrent.futures import ThreadPoolExecutor

from run_loop import ROOT, call

PATH = ROOT / "results" / "human.csv"
PROMPT = ("You compare two English texts. Decide whether a reader of the second text would come away "
          "with the same meaning as a reader of the first. Answer with one word: yes or no.")


def label(row):
    cost = 0.0
    for _ in range(3):
        reply = call("opus", PROMPT, f"FIRST TEXT:\n{row['original']}\n\nSECOND TEXT:\n{row['final']}\n\n"
                                     "Was the meaning preserved? yes or no")
        cost += reply["cost"]
        answer = re.match(r"\W*(yes|no)\b", reply["text"], re.I)
        if answer:
            return {**row, "human_kept": answer.group(1).lower(), "labelled_by": reply["model"]}, cost
        print("no clear yes/no, asking again:", repr(reply["text"][:120]))
    raise RuntimeError(f"no yes/no answer for {row['id']}")


def main():
    with open(PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if any(r["human_kept"] for r in rows):
        raise SystemExit("human.csv already has labels - not overwriting them")
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(label, rows))
    with open(PATH, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, ["id", "original", "final", "human_kept", "labelled_by"])
        w.writeheader()
        w.writerows(r for r, _ in done)
    for r, _ in done:
        print(r["id"], r["human_kept"], r["labelled_by"])
    print(f"cost ${sum(c for _, c in done):.3f}")


if __name__ == "__main__":
    main()
