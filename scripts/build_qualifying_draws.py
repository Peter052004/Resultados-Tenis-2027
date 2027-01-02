import json
from pathlib import Path
import pymupdf as fitz
import sys

ROOT = Path(__file__).resolve().parents[1]
# GitHub Actions executes this file directly, so Python initially adds only
# the scripts/ directory to sys.path. Add the repository root for package imports.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_main_draws import parse_draw
REGISTRY = ROOT / "draw-sources.json"
STATUS = ROOT / "draw-status.json"
OUT = ROOT / "qualifying-draws.json"


def main():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    status_by_id = {item["id"]: item for item in status.get("draws", [])}
    items = []
    errors = []

    for source in registry.get("sources", []):
        if source.get("draw_type") != "qualifying":
            continue
        checked = status_by_id.get(source["id"], {})
        if not checked.get("available") or not checked.get("file"):
            continue

        pdf_path = ROOT / checked["file"]
        if not pdf_path.exists():
            errors.append(f'{source["id"]}: no existe {checked["file"]}')
            continue

        with fitz.open(pdf_path) as doc:
            source_text = "\n".join(page.get_text("text", sort=True) for page in doc)
        players = parse_draw(source_text, source["draw_size"])
        positions = [player["position"] for player in players]
        expected = list(range(1, source["draw_size"] + 1))
        if positions != expected:
            missing = sorted(set(expected) - set(positions))
            errors.append(f'{source["id"]}: posiciones ausentes o duplicadas; faltan {missing}')
            continue

        warnings = [
            f'Nombre posiblemente truncado en posición {p["position"]}: {p["name"]}'
            for p in players
            if p["kind"] == "player" and ("…" in p["name"] or "..." in p["name"])
        ]
        warnings.extend(
            f'País no indicado en el PDF oficial: posición {p["position"]} ({p["name"]})'
            for p in players if p["kind"] == "player" and not p.get("country")
        )
        items.append({
            "id": source["id"],
            "tour": source["tour"],
            "tournament": source["tournament"],
            "draw_type": "qualifying",
            "source_pdf": checked["file"],
            "draw_size": source["draw_size"],
            "players": players,
            "quality_warnings": warnings,
            "first_round_matches": [
                {"match": i + 1, "player1_position": i * 2 + 1, "player2_position": i * 2 + 2}
                for i in range(source["draw_size"] // 2)
            ],
        })

    # Keep manually transcribed draws (provided source images) when rebuilding official catalogs.
    manual_path = ROOT / "manual-draws.json"
    if manual_path.exists():
        manual_data = json.loads(manual_path.read_text(encoding="utf-8"))
        items.extend(item for item in manual_data.get("tournaments", []) if item.get("draw_type") == "qualifying" and item.get("id") not in {existing.get("id") for existing in items})

    if errors:
        raise SystemExit("No se publican cuadros de previa incompletos:\n" + "\n".join(errors))

    OUT.write_text(
        json.dumps({
            "season": registry.get("season"),
            "generated_at": status.get("generated_at"),
            "tournaments": items,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUT.relative_to(ROOT)),
        "tournaments": [
            {"id": item["id"], "players": len(item["players"]), "draw_size": item["draw_size"],
             "warnings": len(item["quality_warnings"])}
            for item in items
        ],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
