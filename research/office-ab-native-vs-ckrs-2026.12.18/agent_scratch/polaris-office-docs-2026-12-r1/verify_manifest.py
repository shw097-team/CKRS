import hashlib, json, sys
from pathlib import Path
src = Path(sys.argv[1])
m = json.loads((src/'CORPUS_MANIFEST.json').read_text(encoding='utf-8'))
ok = True
for f in m['files']:
    p = src / f['relative_path']
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    status = 'OK' if h == f['sha256'] and p.stat().st_size == f['bytes'] else 'MISMATCH'
    if status != 'OK': ok = False
    print(f"{status}\t{f['relative_path']}\t{h[:16]}...\t{p.stat().st_size}")
print('ALL_FILES_MATCH' if ok else 'HASH_MISMATCH')
