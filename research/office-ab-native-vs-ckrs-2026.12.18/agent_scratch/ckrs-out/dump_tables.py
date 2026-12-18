import json, pathlib
root = pathlib.Path(r"<WORKSPACE>\ckrs-out\polaris-v2")
for name in ["02_方案C規格_v2_舊版","03_方案C規格_v3","07_採購單_PO-261121"]:
    doc=json.loads((root/name/"document.json").read_text(encoding="utf-8"))
    print("\n=====",name,"=====")
    for t in doc.get("tables") or []:
        print("TABLE", t.get("table"), "locator", t.get("locator"))
        for c in t.get("cells") or []:
            print(f"  [{c.get('locator')}] {c.get('text')}")
