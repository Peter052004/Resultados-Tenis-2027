import hashlib
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "official-draws"
OUT.mkdir(exist_ok=True)

# Fuentes PDF oficiales ya verificadas. Se ampliará esta lista con cada torneo.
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
        "url": "https://wtafiles.wtatennis.com/pdf/draws/2027/800/MDS.pdf",
    },
]

def check(source):
    request = urllib.request.Request(
        source["url"],
        headers={"User-Agent": "TennisDrawManager/1.0 (official draw availability checker)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read()
            content_type = response.headers.get("Content-Type", "")
        if not data.startswith(b"%PDF") and "pdf" not in content_type.lower():
            raise ValueError("La fuente no ha devuelto un PDF.")
        digest = hashlib.sha256(data).hexdigest()
        filename = f'{source["id"]}.pdf'
        path = OUT / filename
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            path.write_bytes(data)
        return {
            **source,
            "available": True,
            "file": f"official-draws/{filename}",
            "sha256": digest,
            "size_bytes": len(data),
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "error": None,
        }
    except Exception as exc:
        return {
            **source,
            "available": False,
            "file": None,
            "sha256": None,
            "size_bytes": 0,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "error": str(exc)[:300],
        }

results = [check(source) for source in SOURCES]
manifest = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "description": "Comprobación de disponibilidad de PDFs oficiales. No implica extracción automática de emparejamientos.",
    "draws": results,
}
(ROOT / "draw-status.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps(manifest, ensure_ascii=False, indent=2))
