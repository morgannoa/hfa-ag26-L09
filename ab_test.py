"""Step 11: is version B better than A? Paired permutation test. Standard library only.

uv run ab_test.py  -> results/ab.md
"""
import csv
import random
from pathlib import Path
from statistics import mean, stdev

RES = Path(__file__).parent / "results"
FLIPS, SEED, ALPHA = 10_000, 0, 0.05


def read(version):
    with open(RES / f"{version}.csv", encoding="utf-8") as f:
        return {(r["text"], r["noise"], r["level"]): r for r in csv.DictReader(f)}


def permutation_p(diffs):
    """One-sided: how often do random sign flips give a mean difference at least this large?"""
    rng = random.Random(SEED)
    observed = sum(diffs)
    hits = sum(sum(d if rng.random() < .5 else -d for d in diffs) >= observed - 1e-12 for _ in range(FLIPS))
    return (hits + 1) / (FLIPS + 1)


def compare(a, b, column):
    va, vb = ([float(side[k][column]) for k in sorted(a)] for side in (a, b))
    diffs = [y - x for x, y in zip(va, vb)]
    return {"name": column, "A": mean(va), "B": mean(vb), "diff": mean(diffs), "p": permutation_p(diffs),
            "effect": mean(diffs) / stdev(diffs), "up": sum(d > 0 for d in diffs),
            "same": sum(d == 0 for d in diffs), "down": sum(d < 0 for d in diffs)}


def main():
    a, b = read("A"), read("B")
    assert a.keys() == b.keys(), "A and B must cover the same texts, noise and levels"
    results = [compare(a, b, c) for c in ("judge_score", "cosine_sim")]
    floor = sum(a[k]["judge_score"] == b[k]["judge_score"] == "1" for k in a)
    lines = ["# A/B test: one-line prompt (A) vs. role + task + format + self-check (B)", "",
             "**H0:** version B is not better than version A.", "",
             f"Pairs: {len(a)} (4 texts x 5 noise conditions, same seed). Paired permutation test, "
             f"{FLIPS:,} random sign flips, seed {SEED}, one-sided.", "",
             "| metric | mean A | mean B | diff (B - A) | p | effect size | pairs up / same / down |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    lines += [f"| {r['name']} | {r['A']:.3f} | {r['B']:.3f} | {r['diff']:+.3f} | {r['p']:.3f} | "
              f"{r['effect']:+.2f} | {r['up']} / {r['same']} / {r['down']} |" for r in results]
    words = [f"{r['name']} p = {r['p']:.3f}" for r in results]
    if all(r["p"] >= ALPHA for r in results):
        verdict = f"we do not reject H0 ({', '.join(words)}): no improvement of B over A was shown."
    else:
        won = [r["name"] for r in results if r["p"] < ALPHA]
        verdict = f"we reject H0 on {' and '.join(won)} ({', '.join(words)})."
    lines += ["", f"**Conclusion:** {verdict}", "",
              f"Floor effect: in {floor} of {len(a)} pairs both versions got the lowest judge score (1), "
              "so those pairs cannot show a difference in either direction.", ""]
    (RES / "ab.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
