# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Supplement to step 10: the same blind stand-in labeller on all 40 loops (A and B).

The prescribed 10-row sheet came back all "no", so it has no positive cases. Instead of re-picking
rows after seeing the labels, every loop is labelled. NOT human labels. -> results/labels_all.csv
"""
import csv
import json
from concurrent.futures import ThreadPoolExecutor

from proxy_labels import label
from run_loop import ROOT


def main():
    rows = []
    for version in "AB":
        with open(ROOT / "results" / f"{version}.csv", encoding="utf-8") as f:
            scores = {r["id"]: r for r in csv.DictReader(f)}
        for line in (ROOT / "runs" / f"log-{version}.jsonl").read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            rows.append({"version": version, "id": d["id"], "original": d["original"], "final": d["final"],
                         "judge_score": scores[d["id"]]["judge_score"],
                         "meaning_preserved": scores[d["id"]]["meaning_preserved"],
                         "cosine_sim": scores[d["id"]]["cosine_sim"]})
    with ThreadPoolExecutor(4) as pool:  # label() passes only `original` and `final` to the model
        done = list(pool.map(label, rows))
    keep = ["version", "id", "human_kept", "labelled_by", "meaning_preserved", "judge_score", "cosine_sim"]
    with open(ROOT / "results" / "labels_all.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keep, extrasaction="ignore")
        w.writeheader()
        w.writerows(r for r, _ in done)
    print("yes:", [f"{r['version']} {r['id']}" for r, _ in done if r["human_kept"] == "yes"])
    print(f"rows {len(done)} cost ${sum(c for _, c in done):.3f}")


if __name__ == "__main__":
    main()
