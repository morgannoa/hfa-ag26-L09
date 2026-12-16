# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Diagnostic only (does not touch A.csv / B.csv): replay one French -> Hebrew step 5 times
with the same prompt and input, to see if a collapsed Hebrew text is a pipeline bug or chance.

uv run repeat_check.py   -> evidence/repeat-check.json
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run_loop import ROOT, call

CASES = [("A", "t3-none-0"), ("B", "t3-char-20"), ("B", "t1-char-40")]


def ok(french, hebrew):
    """Rough health check: mostly Hebrew letters and a plausible length."""
    letters = re.findall(r"[^\W\d_]", hebrew)
    share = sum("א" <= c <= "ת" for c in letters) / max(1, len(letters))
    return share > 0.8 and len(hebrew) > 0.4 * len(french) and "�" not in hebrew


def main():
    out = []
    for version, rid in CASES:
        logs = (ROOT / "runs" / f"log-{version}.jsonl").read_text(encoding="utf-8").splitlines()
        row = next(d for d in map(json.loads, logs) if d["id"] == rid)
        prompt = (ROOT / "versions" / version / "translator-he.md").read_text(encoding="utf-8")
        with ThreadPoolExecutor(5) as pool:
            tries = [r["text"] for r in pool.map(lambda _: call("haiku", prompt, row["french"]), range(5))]
        good = [ok(row["french"], t) for t in tries]
        print(f"{version} {rid:<11} original run: {'ok' if ok(row['french'], row['hebrew']) else 'COLLAPSED'}"
              f" | 5 replays: {sum(good)} ok, {5 - sum(good)} collapsed")
        out.append({"version": version, "id": rid, "french": row["french"],
                    "original_hebrew": row["hebrew"], "replays": tries, "replay_ok": good})
    Path(ROOT / "evidence" / "repeat-check.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
