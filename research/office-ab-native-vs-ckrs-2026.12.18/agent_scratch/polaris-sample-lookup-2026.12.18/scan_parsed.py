import json, glob, os, sys, re
base = sys.argv[1]
outdir = os.path.join(base, "text")
os.makedirs(outdir, exist_ok=True)
terms = ["樣品","SMP","申請","寄達","收件","到貨","送樣","林書宜","快遞","追蹤"]
for f in sorted(glob.glob(os.path.join(base, "parsed", "*", "document.json"))):
    d = json.load(open(f, encoding="utf-8"))
    lines = []
    lines.append(f"### {d['path']} | doc_id={d['doc_id']} | sha256={d['source_sha256']} | status={d['parse_status']}")
    for i, b in enumerate(d.get("blocks", [])):
        txt = b.get("text") or ""
        if not txt.strip():
            continue
        loc = b.get("locator") or {}
        lines.append(f"[block {i} loc={json.dumps(loc, ensure_ascii=False)}] {txt}")
    for ti, t in enumerate(d.get("tables", [])):
        lines.append(f"[table {ti} loc={t.get('locator')}]")
        for c in t.get("cells", []):
            if (c.get("text") or "").strip():
                lines.append(f"  {c.get('locator')} = {c.get('text')}")
    for pi, p in enumerate(d.get("pages", [])):
        if isinstance(p, dict):
            pt = p.get("text") or ""
            if pt.strip():
                lines.append(f"[page {pi} loc={p.get('locator') or p.get('page')}] {pt}")
    text = "\n".join(lines)
    name = os.path.basename(os.path.dirname(f)) + ".txt"
    open(os.path.join(outdir, name), "w", encoding="utf-8").write(text)
    # keyword hits
    hits = []
    for ln in lines:
        if any(t in ln for t in terms):
            hits.append(ln)
    print(f"===== {d['path']} | chars={len(text)} | keyword-lines={len(hits)} =====")
    for h in hits[:40]:
        print("  " + (h if len(h) <= 300 else h[:300] + " ..."))