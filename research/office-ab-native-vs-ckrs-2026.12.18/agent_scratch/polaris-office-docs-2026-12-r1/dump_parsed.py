import json, sys
from pathlib import Path
p = Path(sys.argv[1])
d = json.loads(p.read_text(encoding='utf-8'))
print(f"### {d['path']} | sha256={d['source_sha256']} | status={d['parse_status']}")
print(f"media_type={d['media_type']} bytes={d['bytes']} warnings={d.get('warnings')}")
print("\n== BLOCKS ==")
for b in d.get('blocks', []):
    loc = b.get('locator')
    kind = b.get('kind')
    text = b.get('text')
    if text is not None:
        print(f"[{loc}] ({kind}) {text}")
    else:
        extra = {k:v for k,v in b.items() if k not in ('locator','kind')}
        print(f"[{loc}] ({kind}) {json.dumps(extra, ensure_ascii=False)[:600]}")
print("\n== TABLES ==")
for t in d.get('tables', []):
    print(f"--- table {t.get('table')} rows={len(t.get('rows', []))} ---")
    if 'cells' in t:
        for c in t['cells']:
            print(f"[{c['locator']}] r{c['row']}c{c['col']}: {c['text']!r}")
    else:
        for r in t.get('rows', []):
            print(r)
print("\n== PAGES ==")
for pg in d.get('pages', []):
    print(json.dumps(pg, ensure_ascii=False)[:4000])
