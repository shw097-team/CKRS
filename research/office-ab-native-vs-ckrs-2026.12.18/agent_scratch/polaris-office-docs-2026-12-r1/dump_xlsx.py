import json, sys
from pathlib import Path
for fp in sys.argv[1:]:
    d = json.loads(Path(fp).read_text(encoding='utf-8'))
    print(f"\n### {d['path']} | sha256={d['source_sha256']} | status={d['parse_status']}")
    for b in d.get('blocks', []):
        print(f"[{b.get('locator')}] {b.get('text')}")
    print('-- tables meta --')
    for t in d.get('tables', []):
        if isinstance(t, dict):
            print({k: (v if not isinstance(v, list) else f'list[{len(v)}]') for k,v in t.items()})
        else:
            print('table item:', type(t), t)
