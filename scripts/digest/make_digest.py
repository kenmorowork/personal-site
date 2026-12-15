#!/usr/bin/env python3
"""Make one morning or evening digest edition (ja + en) from the news files.

    python3 scripts/digest/make_digest.py --date 2026-12-15 --slot am
    python3 scripts/digest/make_digest.py --date 2026-12-15 --slot pm --dry-run

What it writes (all reviewable before commit):
  src/content/digest/YYYY-MM-DD-{am,pm}-ja.md and -en.md
  public/og/digest/YYYY-MM-DD-{am,pm}-ja.png and -en.png  (1200x630 link card)

Selection rule (see docs/NEWS-DIGEST.md):
  * candidates: news dated on the edition day or the day before, not a
    duplicate, and not already used in an earlier edition;
  * score: Japanese-listed company with a code +2; Ken's coverage sectors
    (machinery & heavy industry, power & energy, materials & chemicals) +3,
    semiconductors +2 (+1 more for equipment or materials), AI & data
    centres +1, Japan macro +2; a covered company named +2; a figure in the
    headline +1;
  * at most 2 items per category, 6 items (never fewer than 5 when there
    are 5 candidates); "why it matters" is the item's own line.
Edit the written files by hand if a pick or a line needs changing; the
site only reads them.

Needs Python 3.9+, PyYAML and Pillow (Pillow only for the link card).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
NEWS = ROOT / "src/content/news"
DIGEST = ROOT / "src/content/digest"
OG = ROOT / "public/og/digest"
SECTORS_TS = ROOT / "src/data/news-sectors.ts"


def sector_aliases() -> dict[str, str]:
    """Read SECTOR_ALIASES from the site's own category list, so a news file
    with an older spelling ("Services", "Machinery") lands in the same
    category here as it does on the site."""
    text = SECTORS_TS.read_text(encoding="utf-8")
    block = re.search(r"SECTOR_ALIASES[^{]*\{(.*?)\n\};", text, re.S)
    out = {}
    for m in re.finditer(r"^\s*(?:'([^']+)'|([^\s:'/][^:]*?)):\s*'([^']+)'", block.group(1) if block else "", re.M):
        out[(m.group(1) or m.group(2)).strip()] = m.group(3)
    return out


ALIASES = sector_aliases()
FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
    "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
]

LATIN_FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]

COVERAGE_SECTORS = {"Machinery & Heavy Industry", "Power & Energy", "Materials & Chemicals"}
JA_CODE = re.compile(r"[（(]\d{3}[0-9A-Z][)）]")
EQUIP_MAT = re.compile(r"装置|材料|素材|ウエハ|基板|フォトレジスト|ガス|equipment|materials?|wafer|substrate|resist", re.I)
JP_MACRO = re.compile(r"日銀|日本|国内|短観|円|BOJ|Japan", re.I)
FIGURE = re.compile(r"\d")
WHY = {
    "ja": re.compile(r"\*\*なぜ重要か[：:]\*\*\s*(.+)"),
    "en": re.compile(r"\*\*Why it matters:?\*\*:?\s*(.+)", re.I),
}
SLOT_JA = {"am": "朝のまとめ", "pm": "夕方のまとめ"}
SLOT_EN = {"am": "Morning briefing", "pm": "Evening briefing"}


def read_md(p: Path):
    text = p.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return None
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def slug_of(p: Path) -> str:
    return re.sub(r"-(ja|en)$", "", p.stem)


def load_news():
    items = {}
    for p in sorted(NEWS.glob("*.md")):
        r = read_md(p)
        if not r:
            continue
        fm, body = r
        lang = fm.get("lang")
        slug = slug_of(p)
        d = fm.get("date")
        d = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d)[:10])
        why = None
        m = WHY.get(lang, WHY["en"]).search(body)
        if m:
            why = m.group(1).strip()
        if fm.get("sector") in ALIASES:
            fm["sector"] = ALIASES[fm["sector"]]
        items.setdefault(slug, {})[lang] = {**fm, "date": d, "why": why, "slug": slug}
    return items


def used_slugs(before: str) -> set[str]:
    used = set()
    for p in DIGEST.glob("*-ja.md"):
        if slug_of(p) >= before:
            continue
        r = read_md(p)
        if r:
            used |= {it["slug"] for it in r[0].get("items", [])}
    return used


def coverage():
    data = json.loads((ROOT / "src/data/companies.json").read_text(encoding="utf-8"))
    meta = json.loads((ROOT / "src/data/company-meta.json").read_text(encoding="utf-8"))
    pats = []
    for c in data.get("companies", []):
        names = [c["name"].split(" Co")[0].split(" Ltd")[0].split(",")[0]]
        ja = (meta.get(c["slug"], {}) or {}).get("nameJa") or c.get("nameJa") or ""
        ja = re.sub(r"^株式会社\s*|\s*株式会社$", "", ja)
        if len(ja) >= 2:
            names.append(ja)
        if re.fullmatch(r"\d{3}[0-9A-Z]", c["ticker"]):
            names.append(f"（{c['ticker']}）")
        pats.append([n for n in names if len(n) >= 2])
    return pats


def score(it: dict, cov) -> int:
    text = f"{it['title']} {it['summary']}"
    s = 0
    if JA_CODE.search(text):
        s += 2
    sec = it["sector"]
    if sec in COVERAGE_SECTORS:
        s += 3
    elif sec == "Semiconductors":
        s += 2 + (1 if EQUIP_MAT.search(text) else 0)
    elif sec == "AI & Data Centres":
        s += 1
    elif sec == "Macro & Policy" and JP_MACRO.search(text):
        s += 2
    if any(any(n in text for n in names) for names in cov):
        s += 2
    if FIGURE.search(it["title"]):
        s += 1
    return s


def pick(news, day: dt.date, slot: str, n: int = 6):
    key = f"{day.isoformat()}-{slot}"
    used = used_slugs(key)
    window = {day, day - dt.timedelta(days=1)}
    cov = coverage()
    cands = []
    for slug, langs in news.items():
        ja, en = langs.get("ja"), langs.get("en")
        if not ja or not en or ja.get("duplicateOf") or slug in used:
            continue
        if ja["date"] not in window or not ja.get("why") or not en.get("why"):
            continue
        cands.append((score(ja, cov), ja["date"], slug))
    cands.sort(key=lambda t: (-t[0], -t[1].toordinal(), t[2]))
    out, per = [], {}
    for _, _, slug in cands:
        sec = news[slug]["ja"]["sector"]
        if per.get(sec, 0) >= 2:
            continue
        out.append(slug)
        per[sec] = per.get(sec, 0) + 1
        if len(out) == n:
            break
    return out


def explain(news, day: dt.date, slot: str) -> str:
    """Why each news item in the window was left out, so a short edition
    never fails without saying what to fix."""
    used = used_slugs(f"{day.isoformat()}-{slot}")
    window = {day, day - dt.timedelta(days=1)}
    lines = []
    for slug, langs in sorted(news.items()):
        ja, en = langs.get("ja"), langs.get("en")
        d = (ja or en or {}).get("date")
        if d not in window:
            continue
        if not ja or not en:
            why = "missing its " + ("ja" if not ja else "en") + " file"
        elif ja.get("duplicateOf"):
            why = "marked duplicateOf"
        elif slug in used:
            why = "already in an earlier edition"
        elif not ja.get("why"):
            why = "ja file has no **なぜ重要か：** line (is the ja file in Japanese?)"
        elif not en.get("why"):
            why = "en file has no **Why it matters:** line"
        else:
            why = "candidate"
        lines.append(f"  {slug}: {why}")
    return "\n".join(lines) or "  (no news dated on this day or the day before)"


def headline_part(t: str, k: int = 40) -> str:
    """The first clause of a Japanese headline, cut at a natural break."""
    t = re.sub(r"\s+", "", t.replace("　", "、"))
    if len(t) <= k:
        return t
    cut = max(t.rfind("、", 0, k), t.rfind("，", 0, k), t.rfind("：", 0, k))
    return t[:cut] if cut >= 14 else t[: k - 1] + "…"


def short(t: str, k: int) -> str:
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= k:
        return t
    for sep in (", but ", " as ", ", ", " after ", " while "):
        i = t.find(sep)
        if 25 <= i <= k:
            return t[:i]
    return t[: t.rfind(" ", 0, k - 1)] + "…"


def write_md(day, slot, lang, slugs, news):
    items = [news[s][lang] for s in slugs]
    top = items[0]
    if lang == "ja":
        title = f"{day.month}月{day.day}日の{SLOT_JA[slot]}：{headline_part(top['title'])}ほか{len(items) - 1}本"
        lead = (
            f"{SLOT_JA[slot]}では、{'、'.join(sorted({news[s]['ja']['sector'] and SECTOR_JA[news[s]['ja']['sector']] for s in slugs}))}"
            f"から{len(items)}本を選びました。最初の1本は「{short(top['title'], 60)}」です。"
        )
    else:
        title = f"{SLOT_EN[slot]}, {day.strftime('%-d %b')}: {short(top['title'], 60)} and {len(items) - 1} more"
        secs = sorted({news[s]['en']['sector'] for s in slugs})
        lead = f"{len(items)} items picked from {', '.join(secs)}. First up: {short(top['title'], 90)}."
    fm = {
        "title": title,
        "date": day.isoformat(),
        "slot": slot,
        "lead": lead,
        "items": [{"slug": s, "why": news[s][lang]["why"]} for s in slugs],
        "lang": lang,
    }
    body = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000)
    path = DIGEST / f"{day.isoformat()}-{slot}-{lang}.md"
    return path, f"---\n{body}---\n", fm


SECTOR_JA = {
    "Semiconductors": "半導体",
    "AI & Data Centres": "AI・データセンター",
    "Power & Energy": "電力・エネルギー",
    "Machinery & Heavy Industry": "機械・重工",
    "Materials & Chemicals": "素材・化学",
    "Macro & Policy": "マクロ・政策",
    "Markets": "市場",
    "China & Taiwan": "中国・台湾",
    "Consumer & Services": "消費・サービス",
    "Technology": "テクノロジー",
}


def font(size):
    from PIL import ImageFont

    for f in FONT_CANDIDATES:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return None


def wrap(draw, text, f, width, max_lines):
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=f) > width:
            lines.append(cur)
            cur = ch
            if len(lines) == max_lines:
                break
        else:
            cur += ch
    if len(lines) < max_lines and cur:
        lines.append(cur)
    if len(lines) == max_lines and "".join(lines) != text:
        lines[-1] = lines[-1][:-1] + "…"
    return lines


def card(path: Path, kicker: str, heads: list[str], foot: str):
    """1200x630 link card: navy band, kicker, numbered headlines."""
    from PIL import Image, ImageDraw, ImageFont

    if font(10) is None:
        print("no Japanese font found; skipping link card", file=sys.stderr)
        return False
    W, H = 1200, 630
    navy, cream, red, ink, grey = "#0A2A52", "#F6F3EC", "#C2412D", "#1B2430", "#5B6676"
    im = Image.new("RGB", (W, H), cream)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 104], fill=navy)
    # brand mark
    d.rectangle([56, 30, 112, 46], fill="white")
    d.rectangle([72, 56, 112, 72], fill="#9DB0C9")
    d.rectangle([112, 56, 128, 72], fill=red)
    latin = next((ImageFont.truetype(f, 32) for f in LATIN_FONTS if Path(f).exists()), font(34))
    d.text((150, 34), "J-Core Fundamental Research", font=latin, fill="white")
    d.text((56, 136), kicker, font=font(40), fill=navy)
    y = 206
    fh = font(34)
    for i, h in enumerate(heads[:4], 1):
        d.text((56, y), f"{i}", font=font(34), fill=red)
        for j, line in enumerate(wrap(d, h, fh, W - 160, 1)):
            d.text((104, y), line, font=fh, fill=ink)
        y += 70
    if len(heads) > 4:
        d.text((104, y), f"ほか{len(heads) - 4}本" if re.search(r"[ぁ-んァ-ン一-龥]", heads[0]) else f"+{len(heads) - 4} more", font=font(28), fill=grey)
    d.line([56, H - 70, W - 56, H - 70], fill="#D8D2C4", width=2)
    d.text((56, H - 54), foot, font=font(24), fill=grey)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)
    return True


def slot_cards():
    """Fallback link cards used when an edition has no picture of its own."""
    for slot in ("am", "pm"):
        card(OG.parent / f"digest-{slot}-ja.png", SLOT_JA[slot], ["押さえておきたいニュースを5〜6本", "それぞれに「なぜ重要か」を添えて"], "jcoreresearch.com ・ 投資判断を促すものではありません")
        card(OG.parent / f"digest-{slot}-en.png", SLOT_EN[slot], ["The 5-6 news items worth knowing", "each with why it matters"], "jcoreresearch.com ・ Not investment advice")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=False, help="edition day, YYYY-MM-DD (JST); default today")
    ap.add_argument("--slot", choices=["am", "pm"], required=False)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--slot-cards", action="store_true", help="only (re)draw the two fallback cards")
    a = ap.parse_args()
    if a.slot_cards:
        slot_cards()
        return
    if not a.slot:
        ap.error("--slot is required")
    day = dt.date.fromisoformat(a.date) if a.date else (dt.datetime.utcnow() + dt.timedelta(hours=9)).date()
    news = load_news()
    slugs = pick(news, day, a.slot)
    if len(slugs) < 3:
        sys.exit(
            f"only {len(slugs)} candidates for {day} {a.slot}; nothing written\n"
            + explain(news, day, a.slot)
        )
    for lang in ("ja", "en"):
        path, text, fm = write_md(day, a.slot, lang, slugs, news)
        if a.dry_run:
            print(text)
            continue
        DIGEST.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        heads = [news[s][lang]["title"] for s in slugs]
        if lang == "ja":
            kicker = f"{day.month}月{day.day}日（{'月火水木金土日'[day.weekday()]}） {SLOT_JA[a.slot]}"
            foot = "jcoreresearch.com ・ 投資判断を促すものではありません"
        else:
            kicker = f"{SLOT_EN[a.slot]} · {day.strftime('%a %-d %b %Y')}"
            foot = "jcoreresearch.com · Not investment advice"
        card(OG / f"{day.isoformat()}-{a.slot}-{lang}.png", kicker, heads, foot)
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
