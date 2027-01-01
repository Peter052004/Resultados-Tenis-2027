import hashlib
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "official-draws"
OUT.mkdir(exist_ok=True)
REGISTRY = ROOT / "draw-sources.json"


def load_sources():
    if not REGISTRY.exists():
        raise SystemExit("No existe draw-sources.json")
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    sources = data.get("sources", [])
    required = ("id", "tour", "tournament", "draw_type", "draw_size", "url")
    seen = set()
    for source in sources:
        missing = [key for key in required if key not in source]
        if missing:
            raise SystemExit(f"Fuente incompleta {source.get('id', '?')}: faltan {missing}")
        if source["id"] in seen:
            raise SystemExit(f"ID de fuente duplicado: {source['id']}")
        seen.add(source["id"])
        if source["tour"] not in {"ATP", "WTA", "CHALLENGER", "ITF"}:
            raise SystemExit(f"Tour no válido en {source['id']}: {source['tour']}")
        if source["draw_type"] not in {"main", "qualifying"}:
            raise SystemExit(f"Tipo de cuadro no válido en {source['id']}")
        if not isinstance(source["draw_size"], int) or source["draw_size"] < 2:
            raise SystemExit(f"Tamaño de cuadro no válido en {source['id']}")
        if not source["url"].startswith("https://"):
            raise SystemExit(f"URL no segura en {source['id']}")
    return sources


def check(source):
    result = {
        **source, "available": False, "status": "error", "file": None,
        "sha256": None, "size_bytes": 0,
        "checked_at": datetime.now(timezone.utc).isoformat(), "error": None,
    }
    request = urllib.request.Request(
        source["url"],
        headers={"User-Agent": "TennisDrawManager/2.0 (+official draw availability checker)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read()
            content_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        result["status"] = "not_published" if exc.code == 404 else "http_error"
        result["error"] = f"HTTP {exc.code}: {exc.reason}"[:300]
        return result
    except Exception as exc:
        result["status"] = "error"
        result["error"] = str(exc)[:300]
        return result

    if not data.startswith(b"%PDF"):
        result["status"] = "invalid_response"
        result["error"] = f"Respuesta no PDF (Content-Type: {content_type or 'desconocido'})."
        return result

    digest = hashlib.sha256(data).hexdigest()
    filename = f'{source["id"]}.pdf'
    path = OUT / filename
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        path.write_bytes(data)

    result.update({
        "available": True, "status": "available",
        "file": f"official-draws/{filename}", "sha256": digest,
        "size_bytes": len(data), "checked_at": datetime.now(timezone.utc).isoformat(),
        "error": None,
    })
    return result


sources = load_sources()
results = [check(source) for source in sources]
manifest = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "description": "Estado de descarga de las fuentes oficiales registradas. Disponible confirma PDF válido; la extracción se valida por separado.",
    "draws": results,
}
(ROOT / "draw-status.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(manifest, ensure_ascii=False, indent=2))
