import json
import re
from pathlib import Path
import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "official-draws"
OUT = ROOT / "main-draws.json"


def parse_draw(text, draw_size):
    rows = []
    for line in text.splitlines():
        match = re.match(r"^\s*(\d{1,2})\s+(.*)$", line)
        if not match:
            continue
        position = int(match.group(1))
        if not 1 <= position <= draw_size:
            continue
        rest = match.group(2).strip()
        if not rest:
            continue

        seed = None
        entry = None
        tokens = rest.split()
        if tokens and tokens[0].isdigit():
            seed = int(tokens.pop(0))
        if tokens and tokens[0] in {"WC", "NG", "Q"}:
            entry = tokens.pop(0)

        remainder = " ".join(tokens).strip()
        if re.match(r"^(Bye)\b", remainder, re.I):
            rows.append({"position": position, "name": "Bye", "seed": seed,
                         "country": None, "entry": entry, "kind": "bye"})
            continue
        if re.match(r"^(Qualifer|Qualifier)\b", remainder, re.I):
            rows.append({"position": position, "name": "Qualifier", "seed": seed,
                         "country": None, "entry": entry, "kind": "qualifier"})
            continue

        # The country code follows the player's name in the official draw.
        # Some PDF lines append the opponent's abbreviated name immediately after it.
        country_match = re.search(r"\s+([A-Z]{3})(?=[A-Z.]|\s|$)", remainder)
        country = country_match.group(1) if country_match else None
        name_part = remainder[:country_match.start()].strip() if country_match else remainder
        # A few lines have no country code; their player name ends at the first
        # large spacing gap in the original line.
        if not country_match:
            raw_after_position = re.sub(r"^\s*\d{1,2}\s+", "", line)
            raw_after_position = re.sub(r"^(?:(?:\d+)\s+)?(?:(?:WC|NG|Q)\s*)?", "", raw_after_position)
            name_part = re.split(r"\s{2,}", raw_after_position.strip())[0].strip()
        name_part = re.sub(r"\s+", " ", name_part)
        if not name_part or not re.search(r"[A-Za-z]", name_part):
            continue
        rows.append({"position": position, "name": name_part.title(),
                     "seed": seed, "country": country, "entry": entry, "kind": "player"})

    # Keep one entry per position, preferring the first line encountered.
    unique = {}
    for row in rows:
        unique.setdefault(row["position"], row)
    return [unique[pos] for pos in sorted(unique)]


items = []
for tour, slug, draw_size in [("ATP", "atp", 32), ("WTA", "wta", 64)]:
    path = PDF / f"brisbane-{slug}-2027.pdf"
    if not path.exists():
        continue
    with fitz.open(path) as doc:
        source_text = "\n".join(page.get_text("text", sort=True) for page in doc)
    players = parse_draw(source_text, draw_size)
    missing = sorted(set(range(1, draw_size + 1)) - {p["position"] for p in players})
    if missing:
        raise SystemExit(f"{tour}: faltan posiciones del cuadro: {missing}")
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
