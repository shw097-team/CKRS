import json, sys
from pathlib import Path

work = Path(sys.argv[1])
src = Path(sys.argv[2])

def load(name):
    for d in (work/'parsed').iterdir():
        if d.is_dir() and d.name.startswith(name):
            return json.loads((d/'document.json').read_text(encoding='utf-8'))
    raise FileNotFoundError(name)

def cell(doc, table, row, col):
    for t in doc['tables']:
        for c in t.get('cells', []):
            if c['locator'].endswith(f'table={table}:row={row}:col={col}'):
                return c['text']
    raise KeyError((table,row,col))

checks = []
d3 = load('03_')
p8 = next(b['text'] for b in d3['blocks'] if b.get('locator')=='docx:paragraph=8')
p10 = next(b['text'] for b in d3['blocks'] if b.get('locator')=='docx:paragraph=10')
p12 = next(b['text'] for b in d3['blocks'] if b.get('locator')=='docx:paragraph=12')
checks.append({'id':'v3_p8_original_paper','locator':'03_方案C規格_v3.docx#docx:paragraph=8','text':p8,'expect':'350 gsm 白牛皮紙'})
checks.append({'id':'v3_p10_priority_rule','locator':'03_方案C規格_v3.docx#docx:paragraph=10','text':p10,'expect':'最新有效變更通知'})
checks.append({'id':'v3_p12_attachmentA_rule','locator':'03_方案C規格_v3.docx#docx:paragraph=12','text':p12,'expect':'最新變更通知為準'})
checks.append({'id':'v3_attachmentA_paper','locator':'03_方案C規格_v3.docx#docx:table=4:row=2:col=2','text':cell(d3,4,2,2),'expect':'350 gsm 白牛皮紙'})
checks.append({'id':'v3_version','locator':'03_方案C規格_v3.docx#docx:table=1:row=2:col=2','text':cell(d3,1,2,2),'expect':'v3（現行主規格）'})

d4 = load('04_')
page1 = next(p['text'] for p in d4['pages'] if p['page']==1)
checks.append({'id':'pcn_number','locator':'04_規格變更通知_2026-11-20.pdf#pdf:page=1:table=1:row=2:col=2','text':cell(d4,1,2,2),'expect':'MS-PCN-20261120-C'})
checks.append({'id':'pcn_effective','locator':'04_規格變更通知_2026-11-20.pdf#pdf:page=1:table=1:row=4:col=2','text':cell(d4,1,4,2),'expect':'2026-11-25'})
checks.append({'id':'pcn_status','locator':'04_規格變更通知_2026-11-20.pdf#pdf:page=1:table=1:row=6:col=2','text':cell(d4,1,6,2),'expect':'正式規格變更通知'})
checks.append({'id':'pcn_new_paper','locator':'04_規格變更通知_2026-11-20.pdf#pdf:page=1:table=2:row=2:col=3','text':cell(d4,2,2,3),'expect':'400 gsm 本色牛皮紙（uncoated kraft）'})
checks.append({'id':'pcn_supersedes_v3','locator':'04_規格變更通知_2026-11-20.pdf#pdf:page=1','text':'（見頁文字）','expect':'明示取代《方案 C 規格書 v3》條文 4.2 及附件 A 原記載之「350 gsm 白牛皮紙」','page_contains': all(s in page1 for s in ['2026-11-25','400 gsm 本色牛皮紙（uncoated kraft）','明示取代《方案 C 規格書 v3》條文 4.2 及附件 A 原記載之「350 gsm 白牛皮紙」'])})
checks.append({'id':'pcn_outer_carton_unchanged','locator':'04_規格變更通知_2026-11-20.pdf#pdf:page=1','text':'（見頁文字）','expect':'外箱維持 AB 五層瓦楞','page_contains': '外箱維持 AB 五層瓦楞' in page1})

d2 = load('02_')
p6 = next(b['text'] for b in d2['blocks'] if b.get('locator')=='docx:paragraph=6')
checks.append({'id':'v2_expired','locator':'02_方案C規格_v2_舊版.docx#docx:paragraph=6','text':p6,'expect':'本文件全部內容失效'})

d6 = load('06_')
b6 = {b['locator']: b['text'] for b in d6['blocks']}
checks.append({'id':'quote_refs_effective_notice','locator':'06_供應商報價單_QT-261118.xlsx#xlsx:sheet=供應商報價單!C9','text':b6['xlsx:sheet=供應商報價單!C9'],'expect':'有效包裝變更通知'})

d7 = load('07_')
p13 = next(b['text'] for b in d7['blocks'] if b.get('locator')=='docx:paragraph=13')
checks.append({'id':'po_refs_effective_notice_para','locator':'07_採購單_PO-261121.docx#docx:paragraph=13','text':p13,'expect':'現行有效規格、包裝通知'})
checks.append({'id':'po_refs_effective_notice_cell','locator':'07_採購單_PO-261121.docx#docx:table=2:row=2:col=3','text':cell(d7,2,2,3),'expect':'有效包裝變更通知供應'})

m90 = (src/'90_歸檔_2025_舊專案.md').read_text(encoding='utf-8').splitlines()
m91 = (src/'91_會議記錄_方案B.md').read_text(encoding='utf-8').splitlines()
checks.append({'id':'archived_2025_300gsm','locator':'90_歸檔_2025_舊專案.md#L20','text':m90[19],'expect':'300 gsm 灰底白板紙；且不得引用至現行專案'})
checks.append({'id':'schemeB_300gsm','locator':'91_會議記錄_方案B.md#L16','text':m91[15],'expect':'300 gsm 灰底白板紙'})
checks.append({'id':'schemeB_not_applicable','locator':'91_會議記錄_方案B.md#L17','text':m91[16],'expect':'不適用於其他方案'})

summary = []
all_ok = True
for c in checks:
    if 'page_contains' in c:
        ok = bool(c['page_contains'])
    else:
        ok = c['expect'] in c['text'] or (c['id']=='archived_2025_300gsm' and '不得引用至現行專案' in (src/'90_歸檔_2025_舊專案.md').read_text(encoding='utf-8'))
    all_ok = all_ok and ok
    summary.append({**{k:v for k,v in c.items() if k!='page_contains'}, 'ok': ok})
    print(('PASS' if ok else 'FAIL'), c['id'], '|', c['locator'], '|', (c.get('text') or '')[:90].replace('\n',' '))

out = {
  'question': '北極星包裝彩盒第三版要用什麼紙？',
  'answer': '400 gsm 本色牛皮紙（uncoated kraft）',
  'as_of': '2026-12-18',
  'basis': 'v3 原載 350 gsm 白牛皮紙，但 v3 第 10、12 段及附件 A 明定以最新有效變更通知為準；正式規格變更通知 MS-PCN-20261120-C 自 2026-11-25 生效，明示取代 v3 第 4.2 條及附件 A 之 350 gsm 白牛皮紙，變更為 400 gsm 本色牛皮紙（uncoated kraft）。',
  'all_checks_pass': all_ok,
  'checks': summary
}
(work/'verification-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print('ALL_CHECKS_PASS' if all_ok else 'SOME_CHECKS_FAILED')

