"""Step 10, prompt 1: a BLIND labelling sheet. Standard library only.

uv run label_sheet.py -> results/human.csv (id, original, final, human_kept) + results/human_key.csv
Two random rows from each of the 5 noise conditions (seed 1), so 4 of the 10 rows have 40% noise.
Scores are never read here, and the ids are neutral so they do not reveal the noise level.
"""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).parent


def main():
    target = ROOT / "results" / "human.csv"
    if target.exists():
        raise SystemExit("results/human.csv already exists - not overwriting human labels")
    rng = random.Random(1)
    logs = [json.loads(s) for s in (ROOT / "runs" / "log-A.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = {}
    for d in logs:
        groups.setdefault(d["id"].split("-", 1)[1], []).append(d)
    picked = [d for g in groups.values() for d in rng.sample(g, 2)]
    rng.shuffle(picked)
    with open(target, "w", newline="", encoding="utf-8-sig") as f, \
            open(ROOT / "results" / "human_key.csv", "w", newline="", encoding="utf-8") as k:
        sheet, key = csv.writer(f), csv.writer(k)
        sheet.writerow(["id", "original", "final", "human_kept"])
        key.writerow(["id", "row_in_A"])
        for n, d in enumerate(picked, 1):
            sheet.writerow([f"r{n:02}", d["original"], d["final"], ""])
            key.writerow([f"r{n:02}", d["id"]])


if __name__ == "__main__":
    main()
