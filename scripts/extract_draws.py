import json
from pathlib import Path
import fitz

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / 'official-draws'
TEXT_DIR = PDF_DIR / 'text'
TEXT_DIR.mkdir(parents=True, exist_ok=True)
summary = []
for pdf_path in sorted(PDF_DIR.glob('*.pdf')):
    try:
        doc = fitz.open(pdf_path)
        pages = [{'page': n, 'text': page.get_text('text', sort=True)} for n, page in enumerate(doc, 1)]
        payload = {'source_pdf': str(pdf_path.relative_to(ROOT)), 'page_count': len(pages), 'pages': pages}
        out = TEXT_DIR / (pdf_path.stem + '.json')
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        preview = '\n'.join(p['text'] for p in pages)
        summary.append({'file': pdf_path.name, 'pages': len(pages), 'output': str(out.relative_to(ROOT)), 'preview': preview[:12000]})
    except Exception as exc:
        summary.append({'file': pdf_path.name, 'error': str(exc)})
print('=== EXTRACCIÓN DE TEXTO DE CUADROS OFICIALES ===')
for item in summary:
    print(json.dumps(item, ensure_ascii=False))
