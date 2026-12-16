# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Render the README images from the real output files (Chrome headless). Nothing is typed in here:
every line comes from evidence/, results/, runs/ or the agents' files.   uv run make_screenshots.py"""
import csv
import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).parent
CHROME = shutil.which("google-chrome") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """body{margin:0;background:#fff;font:15px/1.5 Menlo,Consolas,monospace;width:1100px}
.cap{background:#1f4e79;color:#fff;font:14px/1.4 Arial;padding:9px 16px}
.term{background:#16181d;color:#e6e6e6;padding:16px 20px}
.l{unicode-bidi:plaintext;white-space:pre-wrap;overflow-wrap:anywhere;min-height:1.5em}
.cmd{color:#7ee0a5}.h{color:#8ec5ff}.bad{color:#ff9d9d}.dim{color:#9aa0aa}
table{border-collapse:collapse;font:13px/1.45 Arial;margin:14px 16px;width:1068px}
td,th{border:1px solid #ccc;padding:6px 8px;vertical-align:top;text-align:left}th{background:#e9eff6}"""


def read(path):
    return (ROOT / path).read_text(encoding="utf-8").strip()


def term(*blocks):
    """blocks: (command, text) pairs, shown like a terminal."""
    out = []
    for command, text in blocks:
        out.append(f'<div class="l cmd">$ {html.escape(command)}</div>')
        for line in text.splitlines():
            kind = "bad" if re.search(r"\bFAIL\b|COLLAPSED", line) else "h" if re.match(r"#|●|\*\*", line) else ""
            out.append(f'<div class="l {kind}">{html.escape(line)}</div>')
        out.append('<div class="l"></div>')
    return f'<div class="term">{"".join(out)}</div>'


def shot(name, source, body):
    page = (f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><div class="cap">Rendered from real '
            f'output, not a photo of the screen. Source: {html.escape(source)}</div>{body}')
    with tempfile.TemporaryDirectory() as tmp:
        src, png = Path(tmp) / "p.html", Path(tmp) / "p.png"
        src.write_text(page, encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/u",
                        "--force-device-scale-factor=1.5", "--window-size=1100,3600", f"--screenshot={png}",
                        src.as_uri()], check=True, capture_output=True, timeout=120)
        img = Image.open(png).convert("RGB")
        box = ImageChops.difference(img, Image.new("RGB", img.size, "white")).getbbox()
        img.crop((0, 0, img.width, min(img.height, box[3] + 12))).save(ROOT / "screenshots" / name, optimize=True)
    print("screenshots/" + name)


def step4_calls():
    """The Agent calls and answers of the blind loop, from the session transcript."""
    text = read("evidence/step04-session.md").split("## Prompt (b)")[0]
    lines = [re.search(r"Session model.*", text).group().replace("`", "")]
    for name, answer in re.findall(r"\*\*Agent\((translator-\w+)\)\*\*.*?Result:\n\n```text\n(.*?)\n```", text, re.S):
        lines += [f"● Agent({name})", *("   " + s for s in answer.splitlines() if s.strip())]
    return "\n".join(lines)


def sheet():
    with open(ROOT / "results" / "human.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    cells = "".join("<tr>" + "".join(f"<td>{html.escape(r[k])}</td>" for k in r) + "</tr>" for r in rows)
    return "<table><tr>" + "".join(f"<th>{k}</th>" for k in rows[0]) + f"</tr>{cells}</table>"


def main():
    (ROOT / "screenshots").mkdir(exist_ok=True)
    agents = [(f"cat .claude/agents/{n}.md", read(f".claude/agents/{n}.md"))
              for n in ("translator-fr", "translator-he", "translator-en")]
    shot("step03-agents.png", ".claude/agents/*.md", term(*agents))
    shot("step04-blind-loop.png", "evidence/step04-session.md", term(
        ("claude -p < evidence/step04a-prompt.txt", step4_calls())))
    shot("step04-t1-loop.png", "runs/t1-loop.md, evidence/step04-leak-metrics.txt", term(
        ("cat runs/t1-loop.md", read("runs/t1-loop.md")),
        ("both finals against the original, with judge_tools.py", read("evidence/step04-leak-metrics.txt"))))
    shot("step05-noise.png", "evidence/step05-*.txt", term(
        ("uv run noise.py texts/t4.txt --demo", read("evidence/step05-noise-demo.txt")),
        ("uv run noise.py texts/t4.txt --type char --level 0.2 --seed 42|42|7 | shasum",
         read("evidence/step05-seed-check.txt"))))
    shot("step06-metrics.png", "evidence/step06-selftest.txt", term(
        ("uv run judge_tools.py --selftest", read("evidence/step06-selftest.txt"))))
    judge = read("evidence/step07-judge-session.md")
    calls = re.findall(r"\*\*(Agent\(judge\)|Bash)\*\*.*?```text\n(.*?)\n```", judge, re.S)
    shown = [f"● {n}  {b}" for n, b in calls] + re.findall(r'^\{"score".*', judge, re.M)[:1]
    shot("step07-judge.png", "evidence/step07-judge-session.md", term(
        ("claude -p  (judge sub-agent on ORIG vs R3)", "\n".join(shown))))
    shot("step08-run-A.png", "evidence/step08-run-A.txt", term(
        ("uv run run_loop.py --version A", read("evidence/step08-run-A.txt"))))
    shot("step08-repeat-check.png", "evidence/repeat-check.txt", term(
        ("uv run repeat_check.py", read("evidence/repeat-check.txt"))))
    shot("step09-plot.png", "evidence/step09-plot.txt", term(
        ("uv run plot.py    (mean score at 0%, 20%, 40% noise)", read("evidence/step09-plot.txt"))))
    shot("step10-sheet.png", "results/human.csv", sheet())
    shot("step10-confusion.png", "results/confusion.md", term(("cat results/confusion.md", read("results/confusion.md"))))
    shot("step11-run-B.png", "evidence/step11-run-B.txt", term(
        ("uv run run_loop.py --version B", read("evidence/step11-run-B.txt"))))
    shot("step11-ab.png", "results/ab.md", term(("cat results/ab.md", read("results/ab.md"))))


if __name__ == "__main__":
    main()
