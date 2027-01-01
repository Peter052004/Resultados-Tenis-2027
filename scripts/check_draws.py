import hashlib
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "official-draws"
OUT.mkdir(exist_ok=True)

# Solo se incluyen identificadores oficiales comprobados en las páginas WTA.
# Los IDs de los PDFs ATP de Hong Kong, Adelaide y Auckland se añadirán
# cuando se verifiquen en ATP Tour/ATP Live; no se generan por suposición.
SOURCES = [
    {
        "id": "brisbane-atp-2027",
        "tour": "ATP",
        "tournament": "Brisbane International",
        "url": "https://www.protennislive.com/posting/2027/339/mds.pdf",
    },
    {
        "id": "brisbane-wta-2027",
        "tour": "WTA",
        "tournament": "Brisbane International",
        "draw_type": "main",
        "url": "https://wtafiles.wtatennis.com/pdf/draws/2027/800/MDS.pdf",
    },
    {
        "id": "brisbane-atp-qualifying-2027",
        "tour": "ATP",
        "tournament": "Brisbane International",
        "draw_type": "qualifying",
        "url": "https://www.protennislive.com/posting/2027/339/qs.pdf",
    },
    {
        "id": "brisbane-wta-qualifying-2027",
        "tour": "WTA",
        "tournament": "Brisbane International",
        "draw_type": "qualifying",
        "url": "https://wtafiles.wtatennis.com/pdf/draws/2027/800/QS.pdf",
    },
    {
        "id": "auckland-wta-2027",
        "tour": "WTA",
        "tournament": "ASB Classic",
        "url": "https://wtafiles.wtatennis.com/pdf/draws/2027/1049/MDS.pdf",
    },
    {
        "id": "adelaide-wta-2027",
        "tour": "WTA",
        "tournament": "Adelaide International",
        "url": "https://wtafiles.wtatennis.com/pdf/draws/2027/2014/MDS.pdf",
    },
    {
        "id": "australian-open-wta-2027",
        "tour": "WTA",
        "tournament": "Australian Open",
        "url": "https://wtafiles.wtatennis.com/pdf/draws/2027/901/MDS.pdf",
    },
]

def result_base(source):
    return {
        "draw_type": source.get("draw_type", "main"),
        **source,
        "available": False,
        "status": "error",
        "file": None,
        "sha256": None,
        "size_bytes": 0,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "error": None,
    }

def check(source):
    result = result_base(source)
    request = urllib.request.Request(
        source["url"],
        headers={"User-Agent": "TennisDrawManager/1.1 (+official draw availability checker)"},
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
        "available": True,
        "status": "available",
        "file": f"official-draws/{filename}",
        "sha256": digest,
        "size_bytes": len(data),
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "error": None,
    })
    return result

results = [check(source) for source in SOURCES]
manifest = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "description": (
        "Comprobación de PDFs oficiales. 'available' confirma que se ha descargado "
        "un PDF; no implica todavía extracción automática de jugadores o emparejamientos. "
        "'not_published' significa que la URL oficial devolvió HTTP 404."
    ),
    "draws": results,
}
(ROOT / "draw-status.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps(manifest, ensure_ascii=False, indent=2))
