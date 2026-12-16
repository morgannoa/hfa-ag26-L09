"""Controlled noise for the translation loop. Standard library only.

uv run noise.py FILE --type char|word --level 0.2 --seed 42
uv run noise.py FILE --demo
"""
import argparse
import random
import re
import sys
from pathlib import Path

KEYS = ["1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"]
WORDS = ("banana spaceship violin penguin umbrella volcano pickle trampoline "
         "cactus submarine waffle dinosaur lighthouse accordion jellyfish "
         "snowman teapot rocket giraffe marshmallow").split()


def _neighbours():
    """Keys that touch each key on a QWERTY keyboard (same row and adjacent rows)."""
    table = {}
    for r, row in enumerate(KEYS):
        for c, ch in enumerate(row):
            near = [row[c + d] for d in (-1, 1) if 0 <= c + d < len(row)]
            for rr in (r - 1, r + 1):
                if 0 <= rr < len(KEYS):
                    near += [KEYS[rr][cc] for cc in (c - 1, c) if 0 <= cc < len(KEYS[rr])]
            table[ch] = near
    return table


NEAR = _neighbours()


def char_noise(text, level, seed):
    """Damage `level` of the letters/digits: neighbour key, delete, or swap with the next one."""
    rng = random.Random(seed)
    out = list(text)
    spots = [i for i, ch in enumerate(text) if ch.lower() in NEAR]
    for i in sorted(rng.sample(spots, round(level * len(spots)))):
        op = rng.choice(["replace", "delete", "swap"])
        can_swap = i + 1 < len(out) and out[i + 1].isalnum()
        if op == "delete":
            out[i] = ""
        elif op == "swap" and can_swap:
            out[i], out[i + 1] = out[i + 1], out[i]
        elif out[i].lower() in NEAR:  # "replace", and "swap" at the end of a word
            new = rng.choice(NEAR[out[i].lower()])
            out[i] = new.upper() if out[i].isupper() else new
    return "".join(out)


def word_noise(text, level, seed):
    """Replace `level` of the words with unrelated English words. Punctuation stays."""
    rng = random.Random(seed)
    words = list(re.finditer(r"\w+(?:[.,'’]\w+)*", text))
    hit = set(rng.sample(range(len(words)), round(level * len(words))))
    parts, pos = [], 0
    for i, m in enumerate(words):
        parts.append(text[pos:m.start()])
        parts.append(rng.choice(WORDS) if i in hit else m.group())
        pos = m.end()
    return "".join(parts) + text[pos:]


def add_noise(text, kind, level, seed):
    if kind == "none" or level == 0:
        return text
    return {"char": char_noise, "word": word_noise}[kind](text, level, seed)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file")
    ap.add_argument("--type", choices=["char", "word"], default="char")
    ap.add_argument("--level", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--demo", action="store_true", help="print char/word at 20%% and 40%%")
    a = ap.parse_args()
    text = Path(a.file).read_text(encoding="utf-8").strip()
    if a.demo:
        for kind in ("char", "word"):
            for level in (0.2, 0.4):
                print(f"{kind} {level:.0%}: {add_noise(text, kind, level, a.seed)}\n")
    else:
        print(add_noise(text, a.type, a.level, a.seed))


if __name__ == "__main__":
    main()
