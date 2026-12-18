import json, sys
from pathlib import Path
src, work = sys.argv[1], Path(sys.argv[2])
reg = {
  "schema_version": 1,
  "scope_id": "polaris-office-docs-2026-12",
  "allowed_base": src,
  "roots": [{
    "root_id": "polaris_docs",
    "family": "knowledge",
    "owner": "user",
    "scope": "user-authorized folder for question: 北極星包裝彩盒第三版要用什麼紙",
    "enabled": True,
    "authorized": True,
    "evidence_ref": "user-request-2026-12-18 polaris-office-docs-2026-12",
    "kind": "directory",
    "path": "."
  }]
}
(work / 'registry.json').write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding='utf-8')
print((work/'registry.json').read_text(encoding='utf-8'))
