import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "draw-sources.json").read_text(encoding="utf-8"))
STATUS = json.loads((ROOT / "draw-status.json").read_text(encoding="utf-8"))
DATA = json.loads((ROOT / "qualifying-draws.json").read_text(encoding="utf-8"))


def fail(message):
    raise SystemExit("ERROR: " + message)


sources = {item["id"]: item for item in REGISTRY.get("sources", []) if item.get("draw_type") == "qualifying"}
status = {item["id"]: item for item in STATUS.get("draws", [])}
draws = DATA.get("tournaments")
if not isinstance(draws, list):
    fail("qualifying-draws.json debe contener tournaments")

seen = set()
for draw in draws:
    draw_id = draw.get("id")
    if not draw_id or draw_id in seen:
        fail(f"ID ausente o duplicado: {draw_id}")
    seen.add(draw_id)
    source = sources.get(draw_id)
    if not source:
        fail(f"{draw_id}: no existe en el registro de previas")
    size = source["draw_size"]
    if draw.get("draw_size") != size or len(draw.get("players", [])) != size:
        fail(f"{draw_id}: número de plazas distinto del registro")
    if [p.get("position") for p in draw["players"]] != list(range(1, size + 1)):
        fail(f"{draw_id}: posiciones incompletas o desordenadas")
    for player in draw["players"]:
        if player.get("kind") not in {"player", "bye", "qualifier"}:
            fail(f"{draw_id}: tipo de plaza incorrecto en posición {player.get('position')}")
        if not isinstance(player.get("name"), str) or not player["name"].strip():
            fail(f"{draw_id}: nombre vacío en posición {player.get('position')}")
    checked = status.get(draw_id, {})
    if not checked.get("available") or checked.get("file") != draw.get("source_pdf"):
        fail(f"{draw_id}: PDF de origen no coincide con descarga validada")
    expected = [
        {"match": i + 1, "player1_position": i * 2 + 1, "player2_position": i * 2 + 2}
        for i in range(size // 2)
    ]
    if draw.get("first_round_matches") != expected:
        fail(f"{draw_id}: emparejamientos de primera ronda incorrectos")

print(f"OK: {len(draws)} cuadros de fase previa validados.")
