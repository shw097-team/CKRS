import json, pathlib
root = pathlib.Path(r"<WORKSPACE>\ckrs-out\polaris-v2")
for d in sorted(root.iterdir()):
    f = d / "document.json"
    if not f.exists():
        continue
    obj = json.loads(f.read_text(encoding="utf-8"))
    doc = obj.get("document", obj)
    print("\n########## " + d.name + " ##########")
    print("parse_status=", doc.get("parse_status"), "media=", doc.get("media_type"))
    blocks = doc.get("blocks") or []
    if blocks:
        for b in blocks:
            t = (b.get("text") or "").strip()
            if not t:
                continue
            print("[" + str(b.get("locator")) + "] " + t.replace("\n", " / "))
    else:
        for c in (doc.get("pages") or []):
            print("PAGE", c.get("page"))
            print(c.get("text"))
    for w in doc.get("warnings") or []:
        print("WARN:", w)
