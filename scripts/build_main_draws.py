import json
import re
from pathlib import Path
import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "official-draws"
OUT = ROOT / "main-draws.json"


def parse_atp(text):
    rows = []
    for line in text.splitlines():
        simple = re.match(r"^\s*(\d+)\s+(Bye|Qualifer|Qualifier)\s*$", line, re.I)
        if simple:
            kind = "bye" if simple.group(2).lower() == "bye" else "qualifier"
            rows.append({"position": int(simple.group(1)), "name": "Bye" if kind == "bye" else "Qualifier",
                         "seed": None, "country": None, "entry": None, "kind": kind})
            continue
        m = re.match(r"^\s*(\d+)\s+(?:(\d+)\s+)?(?:(WC|NG|Q)\s+)?(.+?)(?:\s{2,}([A-Z]{3}))\s*$", line)
        if not m:
            continue
        pos, seed, flag, raw, country = m.groups()
        raw = raw.strip()
        rows.append({"position": int(pos), "name": " ".join(x.capitalize() for x in raw.split()),
                     "seed": int(seed) if seed else None, "country": country,
                     "entry": flag, "kind": "player"})
    return rows


def parse_wta(text):
    rows = []
    for line in text.splitlines():
        simple = re.match(r"^\s*(\d+)\s+(?:(Q|WC)\s+)?(Bye|Qualifer|Qualifier)\s*$", line, re.I)
        if simple:
            pos, flag, raw = simple.groups()
            kind = "bye" if raw.lower() == "bye" else "qualifier"
            rows.append({"position": int(pos), "name": "Bye" if kind == "bye" else "Qualifier",
                         "seed": None, "country": None, "entry": flag, "kind": kind})
            continue
        m = re.match(r"^\s*(\d+)\s+(?:(\d+)\s+)?(Q|WC)?\s*([A-Z][A-Z .\-']+?)\s{2,}([A-Z]{3})(?:\s|$)", line)
        if not m:
            continue
        pos, seed, flag, raw, country = m.groups()
        rows.append({"position": int(pos), "name": " ".join(x.capitalize() for x in raw.strip().split()),
                     "seed": int(seed) if seed else None, "country": country,
                     "entry": flag, "kind": "player"})
    return rows


items = []
for tour, slug, parser, draw_size in [
    ("ATP", "atp", parse_atp, 32),
    ("WTA", "wta", parse_wta, 64),
]:
    path = PDF / f"brisbane-{slug}-2027.pdf"
    if not path.exists():
        continue
    with fitz.open(path) as doc:
        source_text = "\n".join(page.get_text("text", sort=True) for page in doc)
    players = parser(source_text)
    items.append({
        "id": f"brisbane-{slug}-2027",
        "tour": tour,
        "tournament": "Brisbane International",
        "draw_type": "main",
        "source_pdf": str(path.relative_to(ROOT)),
        "draw_size": draw_size,
        "players": players,
        "first_round_matches": [
            {"match": i + 1, "player1_position": i * 2 + 1, "player2_position": i * 2 + 2}
            for i in range(draw_size // 2)
        ],
    })

OUT.write_text(json.dumps({"season": 2027, "tournaments": items}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "output": str(OUT.relative_to(ROOT)),
    "tournaments": [{"id": item["id"], "players": len(item["players"]), "draw_size": item["draw_size"]}
                    for item in items],
}, ensure_ascii=False))
