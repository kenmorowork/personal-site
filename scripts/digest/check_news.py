"""Fail when a Japanese news file is not in Japanese or has no
"なぜ重要か" line, so a bad file shows up as a red check on the push
that added it instead of as a missing digest edition hours later.

Usage: python3 scripts/digest/check_news.py [files...]
With no files, checks every *-ja.md in src/content/news.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NEWS = ROOT / "src/content/news"
JP = re.compile(r"[぀-ヿ一-鿿]")
KANA = re.compile(r"[぀-ヿ]")
WHY = re.compile(r"\*\*なぜ重要か[：:]\*\*\s*\S")


def problems(p: Path) -> list[str]:
    text = p.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return ["no front matter"]
    fm, body = m.groups()
    if re.search(r"^duplicateOf:", fm, re.M):
        return []
    out = []
    title = re.search(r"^title:\s*(.*)$", fm, re.M)
    summary = re.search(r"^summary:\s*(.*)$", fm, re.M)
    if not title or not JP.search(title.group(1)):
        out.append("title is not in Japanese")
    if not summary or not KANA.search(summary.group(1)):
        out.append("summary is not in Japanese")
    if not WHY.search(body):
        out.append("no **なぜ重要か：** line")
    return out


def main(argv: list[str]) -> int:
    files = [Path(a) for a in argv if a.endswith("-ja.md")] if argv else sorted(NEWS.glob("*-ja.md"))
    bad = 0
    for p in files:
        if not p.exists():
            continue
        for msg in problems(p):
            print(f"::error file={p}::{p.name}: {msg}")
            bad += 1
    print(f"checked {len(files)} Japanese news files, {bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
