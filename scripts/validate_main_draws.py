import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "draw-sources.json").read_text(encoding="utf-8"))
STATUS = json.loads((ROOT / "draw-status.json").read_text(encoding="utf-8"))
DATA = json.loads((ROOT / "main-draws.json").read_text(encoding="utf-8"))


def fail(message):
    raise SystemExit("ERROR: " + message)


sources = {item["id"]: item for item in REGISTRY.get("sources", []) if item.get("draw_type") == "main"}
status = {item["id"]: item for item in STATUS.get("draws", [])}
tournaments = DATA.get("tournaments")
if not isinstance(tournaments, list):
    fail("main-draws.json debe contener una lista tournaments")

seen_ids = set()
for draw in tournaments:
    draw_id = draw.get("id")
    if not draw_id or draw_id in seen_ids:
        fail(f"ID de torneo ausente o duplicado: {draw_id}")
    seen_ids.add(draw_id)
    source = sources.get(draw_id)
    if not source:
        fail(f"{draw_id}: no existe en draw-sources.json como cuadro principal")
    if draw.get("tour") != source["tour"] or draw.get("tournament") != source["tournament"]:
        fail(f"{draw_id}: metadatos distintos del registro de fuentes")
    size = draw.get("draw_size")
    if size != source["draw_size"] or not isinstance(size, int) or size < 2 or size & (size - 1):
        fail(f"{draw_id}: draw_size no coincide o no es potencia de dos")
    players = draw.get("players")
    if not isinstance(players, list) or len(players) != size:
        fail(f"{draw_id}: se esperaban {size} posiciones")
    positions = [p.get("position") for p in players]
    if positions != list(range(1, size + 1)):
        fail(f"{draw_id}: posiciones duplicadas, desordenadas o incompletas")
    seeds = []
    missing_countries = []
    for player in players:
        kind = player.get("kind")
        if kind not in {"player", "bye", "qualifier"}:
            fail(f"{draw_id}: tipo de plaza no válido en posición {player.get('position')}")
        name = player.get("name")
        if not isinstance(name, str) or not name.strip():
            fail(f"{draw_id}: nombre vacío en posición {player.get('position')}")
        if "…" in name or "..." in name:
            fail(f"{draw_id}: nombre truncado publicado en posición {player.get('position')}")
        if kind == "bye" and name.lower() != "bye":
            fail(f"{draw_id}: plaza BYE mal identificada")
        if kind == "qualifier" and name.lower() not in {"qualifier", "qualifer"}:
            fail(f"{draw_id}: plaza qualifier mal identificada")
        country = player.get("country")
        if country is not None and (not isinstance(country, str) or len(country) != 3 or not country.isalpha() or not country.isupper()):
            fail(f"{draw_id}: código de país no válido en posición {player.get('position')}")
        if kind == "player" and country is None:
            missing_countries.append(player["position"])
        correction = player.get("correction")
        if correction and (not correction.get("source", "").startswith("https://") or not correction.get("reason")):
            fail(f"{draw_id}: corrección sin evidencia válida en posición {player.get('position')}")
        seed = player.get("seed")
        if seed is not None:
            if not isinstance(seed, int) or not 1 <= seed <= size:
                fail(f"{draw_id}: seed no válida en posición {player.get('position')}")
            seeds.append(seed)
    if len(seeds) != len(set(seeds)):
        fail(f"{draw_id}: hay cabezas de serie duplicadas")
    expected_matches = [
        {"match": i + 1, "player1_position": i * 2 + 1, "player2_position": i * 2 + 2}
        for i in range(size // 2)
    ]
    if draw.get("first_round_matches") != expected_matches:
        fail(f"{draw_id}: emparejamientos de primera ronda no coinciden con las posiciones")
    checked = status.get(draw_id, {})
    if not checked.get("available") or draw.get("source_pdf") != checked.get("file"):
        fail(f"{draw_id}: fuente PDF no coincide con la descarga validada")
    warnings = draw.get("quality_warnings", [])
    if not isinstance(warnings, list):
        fail(f"{draw_id}: quality_warnings debe ser una lista")
    if missing_countries and len(warnings) < len(missing_countries):
        fail(f"{draw_id}: faltan avisos para países no indicados en el PDF")
    if missing_countries:
        print(f"AVISO {draw_id}: países no indicados en el PDF oficial en posiciones {missing_countries}")

print(f"OK: {len(tournaments)} cuadros principales validados.")
