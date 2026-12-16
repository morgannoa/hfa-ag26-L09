# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Manager agent: runs the whole experiment with one command.

uv run run_loop.py --version A      4 texts x 5 noise conditions = 20 loops = 80 calls
uv run run_loop.py --version A --only t1 --dry   (one text, writes nothing)
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

import judge_tools
from noise import add_noise

ROOT = Path(__file__).parent
CONDITIONS = [("none", 0.0), ("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
SEED, WORKERS, RETRIES = 42, 4, 3
STEPS = ("fr", "he", "en")
FIELDS = ["text", "noise", "level", "cosine_sim", "levenshtein_sim", "judge_score",
          "meaning_preserved", "input_tokens", "output_tokens", "cost_usd", "seconds",
          # extra columns for the 10/90 audit (step 12) and for joining with human.csv
          "id", "translator_tokens", "translator_cost_usd", "judge_tokens", "judge_cost_usd"]
CLAUDE = shutil.which("claude")
EMPTY_DIR = tempfile.mkdtemp(prefix="clean-agent-")  # no project files around the agent
METRICS_LOCK = Lock()


def call(model, system, text):
    """One `claude -p` = one agent that is born, answers once and dies.
    --safe-mode drops CLAUDE.md, skills, plugins and MCP, so nothing leaks into the context."""
    cmd = [CLAUDE, "-p", "--model", model, "--system-prompt", system, "--output-format", "json",
           "--safe-mode", "--tools", "", "--no-session-persistence"]
    for attempt in range(1, RETRIES + 1):
        run = subprocess.run(cmd, input=text, capture_output=True, text=True,
                             encoding="utf-8", cwd=EMPTY_DIR, timeout=300)
        try:
            data = json.loads(run.stdout)
            if not data["is_error"]:
                break
            problem = data["result"]
        except (json.JSONDecodeError, KeyError):
            problem = (run.stderr or run.stdout)[-300:]
        if attempt == RETRIES:
            raise RuntimeError(f"claude failed {RETRIES} times: {problem}")
        time.sleep(5 * attempt)
    u = data["usage"]
    tokens_in = sum(u.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                          "cache_read_input_tokens"))
    return {"text": data["result"].strip(), "model": ",".join(data["modelUsage"]), "in": tokens_in,
            "out": u["output_tokens"], "cost": data["total_cost_usd"]}


def judge(prompt, original, final, metrics):
    """The judge sees ORIGINAL, FINAL and the metrics. Never the noise, French or Hebrew."""
    message = (f"ORIGINAL:\n{original}\n\nFINAL:\n{final}\n\n"
               f"METRICS (judge_tools.py already ran): {json.dumps(metrics)}")
    reply = call("sonnet", prompt, message)
    verdict = json.loads(re.search(r"\{.*\}", reply["text"], re.S).group())
    assert 1 <= verdict["score"] <= 5 and isinstance(verdict["meaning_preserved"], bool)
    return reply, verdict


def one_loop(job):
    version, path, kind, level = job
    start = time.time()
    prompts = {s: (ROOT / "versions" / version / f"translator-{s}.md").read_text(encoding="utf-8")
               for s in STEPS}
    original = path.read_text(encoding="utf-8").strip()
    noisy = add_noise(original, kind, level, SEED)  # noise only before translator-fr
    calls, text = [], noisy
    for step in STEPS:
        calls.append(call("haiku", prompts[step], text))
        text = calls[-1]["text"]
    with METRICS_LOCK:  # one embedding model shared by the threads
        metrics = judge_tools.metrics(original, text)
        tokens = judge_tools.n_tokens(text)
    judge_prompt = (ROOT / "versions" / "judge.md").read_text(encoding="utf-8")
    reply, verdict = judge(judge_prompt, original, text, metrics)
    tok = [c["in"] + c["out"] for c in calls]
    row = {"text": path.stem, "noise": kind, "level": level, "cosine_sim": metrics["cosine_sim"],
           "levenshtein_sim": metrics["levenshtein_sim"], "judge_score": verdict["score"],
           "meaning_preserved": verdict["meaning_preserved"],
           "input_tokens": sum(c["in"] for c in calls) + reply["in"],
           "output_tokens": sum(c["out"] for c in calls) + reply["out"],
           "cost_usd": round(sum(c["cost"] for c in calls) + reply["cost"], 6),
           "seconds": round(time.time() - start, 1), "id": f"{path.stem}-{kind}-{int(level * 100)}",
           "translator_tokens": sum(tok), "translator_cost_usd": round(sum(c["cost"] for c in calls), 6),
           "judge_tokens": reply["in"] + reply["out"], "judge_cost_usd": round(reply["cost"], 6)}
    log = {"id": row["id"], "version": version, "seed": SEED, "original": original, "noisy": noisy,
           "french": calls[0]["text"], "hebrew": calls[1]["text"], "final": text,
           "final_embedding_tokens": tokens, "metrics": metrics, "verdict": verdict,
           "models": [c["model"] for c in calls] + [reply["model"]], "row": row}
    return row, log


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", choices=["A", "B"], required=True)
    ap.add_argument("--only", help="run a single text, e.g. t1")
    ap.add_argument("--dry", action="store_true", help="print, do not save")
    a = ap.parse_args()
    texts = [p for p in sorted((ROOT / "texts").glob("t*.txt")) if a.only in (None, p.stem)]
    jobs = [(a.version, p, kind, level) for p in texts for kind, level in CONDITIONS]
    judge_tools.model()  # load once, before the threads start
    start, results = time.time(), []
    with ThreadPoolExecutor(WORKERS) as pool:
        for n, (row, log) in enumerate(pool.map(one_loop, jobs), 1):
            results.append((row, log))
            mark = "OK" if row["meaning_preserved"] else "FAIL"
            print(f"[{n:2}/{len(jobs)}] {row['text']} {row['noise']:<4} {row['level']} "
                  f"cos {row['cosine_sim']:.2f} judge {row['judge_score']} {mark}")
    if not a.dry:
        with open(ROOT / "results" / f"{a.version}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(r for r, _ in results)
        (ROOT / "runs" / f"log-{a.version}.jsonl").write_text(
            "".join(json.dumps(g, ensure_ascii=False) + "\n" for _, g in results), encoding="utf-8")
        print(f"saved results/{a.version}.csv - runs/log-{a.version}.jsonl")
    total = {k: sum(r[k] for r, _ in results) for k in ("input_tokens", "output_tokens", "cost_usd")}
    m, s = divmod(round(time.time() - start), 60)
    print(f"{4 * len(jobs)} calls - {total['input_tokens'] / 1000:.0f}k tokens in - "
          f"{total['output_tokens'] / 1000:.1f}k out - ${total['cost_usd']:.2f} - {m}m{s:02}s")


if __name__ == "__main__":
    main()
