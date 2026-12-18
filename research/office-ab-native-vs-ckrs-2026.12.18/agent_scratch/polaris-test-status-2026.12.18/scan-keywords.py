import json, pathlib, re
work = pathlib.Path(r"<WORKSPACE>\work\polaris-test-status-2026.12.18")
terms = ["防潑水", "潑水", "防水", "測試", "報告", "合格", "實驗室", "結果", "判定", "檢驗", "送樣", "收件", "回報", "樣品"]
print("=== MATURE-PARSED DOCUMENTS ===")
for p in sorted((work/"parsed").glob("*/document.json")):
    doc = json.loads(p.read_text(encoding="utf-8"))
    items = []
    def walk(node, locator=None, key=None):
        if isinstance(node, dict):
            loc = node.get("locator") if isinstance(node.get("locator"), str) else locator
            for k, v in node.items():
                if k == "locator": continue
                walk(v, loc, k)
        elif isinstance(node, list):
            for v in node: walk(v, locator, key)
        elif isinstance(node, str):
            items.append((locator or "(no-locator)", key, node))
    walk(doc)
    seen = set()
    hits=[]
    for loc,key,text in items:
        if (loc,text) in seen: continue
        seen.add((loc,text))
        found=[t for t in terms if t in text]
        if found:
            hits.append((loc,key,text.replace("\n"," / "),found))
    print(f"-- {doc['path']} | parse_status={doc.get('parse_status')} | hits={len(hits)}")
    for loc,key,text,found in hits:
        print(f"  [{','.join(found)}] {loc} :: {text[:500]}")
print("\n=== PLAINTEXT / MARKDOWN FILES ===")
src = pathlib.Path(r"<AUTHORIZED_CORPUS_ROOT>")
for f in sorted(src.iterdir()):
    if f.suffix.lower() not in (".md", ".txt", ".csv", ".json"): continue
    try: lines=f.read_text(encoding="utf-8-sig").splitlines()
    except Exception: continue
    hits=[]
    for n,line in enumerate(lines,1):
        found=[t for t in terms if t in line]
        if found: hits.append((n,line.strip(),found))
    if hits:
        print(f"-- {f.name} | hits={len(hits)}")
        for n,line,found in hits:
            print(f"  L{n} [{','.join(found)}] :: {line[:500]}")
