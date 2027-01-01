import json, re
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[1]
PDF=ROOT/'official-draws'
OUT=ROOT/'main-draws.json'
def parse_atp(text):
    rows=[]
    for line in text.splitlines():
        m=re.match(r'^\s*(\d+)\s+(?:(\d+)\s+)?(?:(WC|NG)\s+)?(.+?)\s+([A-Z]{3})\s*$',line)
        if not m:
            simple=re.match(r'^\\s*(\\d+)\\s+(Bye|Qualifer|Qualifier)\\s*
        if raw.lower()=='qualifier': name='Qualifier'; kind='qualifier'
        elif raw.lower()=='bye': name='Bye'; kind='bye'
        else: name=' '.join(x.capitalize() for x in raw.split()); kind='player'
        rows.append({'position':pos,'name':name,'seed':seed,'country':m.group(5),'entry':flag,'kind':kind})
    return rows
def parse_wta(text):
    rows=[]
    for line in text.splitlines():
        m=re.match(r'^\s*(\d+)\s+(?:(\d+)\s+)?(Q|WC)?\s*([A-Z][A-Z .\-\']+?)\s{2,}([A-Z]{3})\b',line)
        if not m: continue
        pos=int(m.group(1)); seed=int(m.group(2)) if m.group(2) else None; flag=m.group(3); raw=m.group(4).strip()
        if raw.lower()=='bye': name='Bye'; kind='bye'
        elif raw.lower().startswith('qualifer') or raw.lower().startswith('qualifier'): name='Qualifier'; kind='qualifier'
        else: name=' '.join(x.capitalize() for x in raw.split()); kind='player'
        rows.append({'position':pos,'name':name,'seed':seed,'country':m.group(5),'entry':flag,'kind':kind})
    return rows
items=[]
for tour,slug,parser in [('ATP','atp',parse_atp),('WTA','wta',parse_wta)]:
    path=PDF/f'brisbane-{slug}-2027.pdf'
    if not path.exists(): continue
    text='\n'.join(p.get_text('text',sort=True) for p in fitz.open(path))
    players=parser(text)
    items.append({'id':f'brisbane-{slug}-2027','tour':tour,'tournament':'Brisbane International','draw_type':'main','source_pdf':str(path.relative_to(ROOT)),'draw_size':32 if tour=='ATP' else 64,'players':players,'first_round_matches':[{'match':i+1,'player1_position':i*2+1,'player2_position':i*2+2} for i in range((32 if tour=='ATP' else 64)//2)]})
OUT.write_text(json.dumps({'season':2027,'tournaments':items},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'output':str(OUT.relative_to(ROOT)),'tournaments':[{'id':x['id'],'players':len(x['players']),'draw_size':x['draw_size']} for x in items]},ensure_ascii=False))
,line,re.I)
            if simple:
                rows.append({'position':int(simple.group(1)),'name':simple.group(2).title(),'seed':None,'country':None,'entry':None,'kind':'bye' if simple.group(2).lower()=='bye' else 'qualifier'})
            continue
        pos=int(m.group(1)); seed=int(m.group(2)) if m.group(2) else None; flag=m.group(3); raw=m.group(4).strip()
        if raw.lower()=='qualifier': name='Qualifier'; kind='qualifier'
        elif raw.lower()=='bye': name='Bye'; kind='bye'
        else: name=' '.join(x.capitalize() for x in raw.split()); kind='player'
        rows.append({'position':pos,'name':name,'seed':seed,'country':m.group(5),'entry':flag,'kind':kind})
    return rows
def parse_wta(text):
    rows=[]
    for line in text.splitlines():
        m=re.match(r'^\s*(\d+)\s+(?:(\d+)\s+)?(Q|WC)?\s*([A-Z][A-Z .\-\']+?)\s{2,}([A-Z]{3})\b',line)
        if not m: continue
        pos=int(m.group(1)); seed=int(m.group(2)) if m.group(2) else None; flag=m.group(3); raw=m.group(4).strip()
        if raw.lower()=='bye': name='Bye'; kind='bye'
        elif raw.lower().startswith('qualifer') or raw.lower().startswith('qualifier'): name='Qualifier'; kind='qualifier'
        else: name=' '.join(x.capitalize() for x in raw.split()); kind='player'
        rows.append({'position':pos,'name':name,'seed':seed,'country':m.group(5),'entry':flag,'kind':kind})
    return rows
items=[]
for tour,slug,parser in [('ATP','atp',parse_atp),('WTA','wta',parse_wta)]:
    path=PDF/f'brisbane-{slug}-2027.pdf'
    if not path.exists(): continue
    text='\n'.join(p.get_text('text',sort=True) for p in fitz.open(path))
    players=parser(text)
    items.append({'id':f'brisbane-{slug}-2027','tour':tour,'tournament':'Brisbane International','draw_type':'main','source_pdf':str(path.relative_to(ROOT)),'draw_size':32 if tour=='ATP' else 64,'players':players,'first_round_matches':[{'match':i+1,'player1_position':i*2+1,'player2_position':i*2+2} for i in range((32 if tour=='ATP' else 64)//2)]})
OUT.write_text(json.dumps({'season':2027,'tournaments':items},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'output':str(OUT.relative_to(ROOT)),'tournaments':[{'id':x['id'],'players':len(x['players']),'draw_size':x['draw_size']} for x in items]},ensure_ascii=False))
