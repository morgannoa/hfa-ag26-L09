# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Numeric tools of the judge: letter distance and semantic (embedding) similarity.

uv run judge_tools.py FILE_A FILE_B   -> JSON {levenshtein_sim, cosine_sim, cosine_dist}
uv run judge_tools.py --selftest      -> the ORIG / R1 / R3 table from the lecture
"""
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

from rapidfuzz.distance import Levenshtein

MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
ORIG = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
R1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
R3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."


@lru_cache(maxsize=1)
def model():
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    from sentence_transformers import SentenceTransformer
    from transformers.utils import logging
    logging.set_verbosity_error()
    logging.disable_progress_bar()
    return SentenceTransformer(MODEL)


def levenshtein_sim(a, b):
    """1 - distance / max(len). 1.0 = identical letters."""
    longest = max(len(a), len(b))
    return 1.0 if longest == 0 else 1 - Levenshtein.distance(a, b) / longest


def cosine_sim(a, b):
    """Dot product of the two normalized sentence embeddings. 1.0 = same direction."""
    va, vb = model().encode([a, b], normalize_embeddings=True)
    return float(va @ vb)


def n_tokens(text):
    """Length in model tokens. Anything past model().max_seq_length is NOT seen by cosine."""
    return len(model().tokenizer(text, truncation=False, verbose=False)["input_ids"])


def metrics(a, b):
    a, b = a.strip(), b.strip()
    cos = cosine_sim(a, b)
    return {"levenshtein_sim": round(levenshtein_sim(a, b), 3),
            "cosine_sim": round(cos, 3), "cosine_dist": round(1 - cos, 3)}


def selftest():
    print(f"{'pair':<12}{'levenshtein':>12}{'cosine':>9}{'cos_dist':>10}")
    for name, text in (("ORIG vs R1", R1), ("ORIG vs R3", R3)):
        lev, cos = levenshtein_sim(ORIG, text), cosine_sim(ORIG, text)  # raw, not pre-rounded
        print(f"{name:<12}{lev:>12.2f}{cos:>9.2f}{1 - cos:>10.2f}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    a, b = (Path(p).read_text(encoding="utf-8") for p in sys.argv[1:])
    print(json.dumps(metrics(a, b)))


if __name__ == "__main__":
    main()
