import json
import re
from pathlib import Path
import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "official-draws"
STATUS = ROOT / "draw-status.json"
REGISTRY = ROOT / "draw-sources.json"
OVERRIDES = ROOT / "draw-overrides.json"
OUT = ROOT / "main-draws.json"


def parse_draw(text, draw_size):
    rows = []
    for line in text.splitlines():
        match = re.match(r"^\s*(\d{1,3})\s+(.*)$", line)
        if not match:
            continue
        position = int(match.group(1))
        if not 1 <= position <= draw_size:
            continue
        rest = match.group(2).strip()
        if re.search(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b|\b20\d{2}\b|\bUSD\b|\$\s*[\d,]", rest, re.I):
            continue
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
        if re.match(r"^Bye\b", remainder, re.I):
            rows.append({"position": position, "name": "Bye", "seed": seed, "country": None, "entry": entry, "kind": "bye"})
            continue
        if re.match(r"^(Qualifer|Qualifier)\b", remainder, re.I):
            rows.append({"position": position, "name": "Qualifier", "seed": seed, "country": None, "entry": entry, "kind": "qualifier"})
            continue

        # ATP/WTA PDFs sometimes place the next bracket's seed immediately after
        # a country code (e.g. JPNN. Osaka). Accept only a 3-letter code boundary.
        country_match = re.search(r"\s+([A-Z]{3})(?=\s|$|[A-Z]\.)", remainder)
        country = country_match.group(1) if country_match else None
        name_part = remainder[:country_match.start()].strip() if country_match else remainder

        # When a country is absent in the official PDF, keep it null. Do not
        # mistake the adjacent bracket column for part of the player's name.
        if not country_match:
            raw = re.sub(r"^\s*\d{1,3}\s+", "", line)
            raw = re.sub(r"^(?:(?:\d+)\s+)?(?:(?:WC|NG|Q)\s*)?", "", raw)
            name_part = re.split(r"\s{2,}", raw.strip())[0].strip()

        name_part = re.sub(r"\s+", " ", name_part)
        if not name_part or not re.search(r"[A-Za-z]", name_part):
            continue
        rows.append({"position": position, "name": name_part.title(), "seed": seed, "country": country, "entry": entry, "kind": "player"})

    unique = {}
    for row in rows:
        unique.setdefault(row["position"], row)
    return [unique[pos] for pos in sorted(unique)]


def main():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    overrides = json.loads(OVERRIDES.read_text(encoding="utf-8")) if OVERRIDES.exists() else {}
    status_by_id = {item["id"]: item for item in status.get("draws", [])}
    items = []
    errors = []
    for source in registry.get("sources", []):
        if source.get("draw_type") != "main":
            continue
        checked = status_by_id.get(source["id"], {})
        if not checked.get("available") or not checked.get("file"):
            continue
        path = ROOT / checked["file"]
        if not path.exists():
            errors.append(f'{source["id"]}: no existe {checked["file"]}')
            continue
        with fitz.open(path) as doc:
            source_text = "\n".join(page.get_text("text", sort=True) for page in doc)
        players = parse_draw(source_text, source["draw_size"])
    
        # Apply only explicit, position-specific corrections with a traceable source.
        for position, correction in overrides.get(source["id"], {}).items():
            target = next((p for p in players if p["position"] == int(position)), None)
            if not target:
                errors.append(f'{source["id"]}: override para posición {position} sin plaza detectada')
                continue
            if not correction.get("name") or not correction.get("evidence_url"):
                errors.append(f'{source["id"]}: override de posición {position} sin nombre o evidencia')
                continue
            target["name"] = correction["name"]
            target["country"] = correction.get("country")
            target["correction"] = {
                "source": correction["evidence_url"],
                "reason": correction.get("reason", "Corrección documentada")
            }
    
        positions = {player["position"] for player in players}
        missing = sorted(set(range(1, source["draw_size"] + 1)) - positions)
        if missing:
            errors.append(f'{source["id"]}: faltan posiciones {missing}')
            continue
    
        truncated = [p["position"] for p in players if p["kind"] == "player" and ("…" in p["name"] or "..." in p["name"])]
        if truncated:
            errors.append(f'{source["id"]}: nombres truncados sin corregir en posiciones {truncated}')
            continue
    
        quality_warnings = []
        for player in players:
            if player["kind"] == "player" and not player.get("country"):
                quality_warnings.append(f'País no indicado en el PDF oficial: posición {player["position"]} ({player["name"]})')
    
        items.append({
            "id": source["id"], "tour": source["tour"],
            "tournament": source["tournament"], "draw_type": "main",
            "source_pdf": checked["file"], "draw_size": source["draw_size"],
            "players": players,
            "quality_warnings": quality_warnings,
            "first_round_matches": [
                {"match": i + 1, "player1_position": i * 2 + 1, "player2_position": i * 2 + 2}
                for i in range(source["draw_size"] // 2)
            ],
        })
    # Keep manually transcribed draws (provided source images) when rebuilding official catalogs.
    manual_path = ROOT / "manual-draws.json"
    if manual_path.exists():
        manual_data = json.loads(manual_path.read_text(encoding="utf-8"))
        items.extend(item for item in manual_data.get("tournaments", []) if item.get("draw_type") == "main" and item.get("id") not in {existing.get("id") for existing in items})

    if errors:
        raise SystemExit("No se publican cuadros incompletos o con nombres truncados sin resolver:\n" + "\n".join(errors))
    OUT.write_text(
        json.dumps({"season": registry.get("season"), "generated_at": status.get("generated_at"), "tournaments": items}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUT.relative_to(ROOT)),
        "tournaments": [{"id": item["id"], "tour": item["tour"], "players": len(item["players"]), "draw_size": item["draw_size"], "quality_warnings": len(item["quality_warnings"])} for item in items],
    }, ensure_ascii=False))
    


if __name__ == "__main__":
    main()
