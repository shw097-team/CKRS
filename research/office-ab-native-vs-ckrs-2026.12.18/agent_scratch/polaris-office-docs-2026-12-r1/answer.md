# 北極星包裝彩盒第三版用紙 — CKRS 查核結果

- 問題：北極星包裝彩盒第三版要用什麼紙？
- 結論：**400 gsm 本色牛皮紙（uncoated kraft）**
- 查核日期：2026-12-18

## 依据与效力链

1. `03_方案C規格_v3.docx`（v3，現行主規格，2026-10-01 生效）
   - 第 4.2 節（`docx:paragraph=8`）與附件 A（`docx:table=4:row=2:col=2`）原記載彩盒用紙為「350 gsm 白牛皮紙」。
   - 但同文件 `docx:paragraph=10` 與 `docx:paragraph=12` 明定：包裝最新有效變更通知與規格書本文或附件 A 不一致時，依最新有效變更通知辦理。
2. `04_規格變更通知_2026-11-20.pdf`（正式規格變更通知 MS-PCN-20261120-C）
   - 通知編號 `pdf:page=1:table=1:row=2:col=2`、發文日 `pdf:page=1:table=1:row=3:col=2`、生效日 `pdf:page=1:table=1:row=4:col=2`（2026-11-25）、文件狀態 `pdf:page=1:table=1:row=6:col=2`（正式規格變更通知）。
   - 變更表 `pdf:page=1:table=2:row=2:col=3`：方案 C 彩盒用紙由「350 gsm 白牛皮紙」變更為「400 gsm 本色牛皮紙（uncoated kraft）」。
   - 頁 1 正文（`pdf:page=1`）：「本通知自 2026-11-25 起生效。生效後，方案 C 彩盒用紙變更為 400 gsm 本色牛皮紙（uncoated kraft），並明示取代《方案 C 規格書 v3》條文 4.2 及附件 A 原記載之『350 gsm 白牛皮紙』。自生效日起，方案 C 彩盒不得再依 v3 原彩盒用紙條文辦理。」
3. 交叉核對
   - `06_供應商報價單_QT-261118.xlsx`：`xlsx:sheet=供應商報價單!C9`「規格依現行主規格書及有效包裝變更通知」。
   - `07_採購單_PO-261121.docx`：`docx:paragraph=13` 與 `docx:table=2:row=2:col=3`「依現行方案 C 規格書及有效包裝變更通知供應」。
4. 排除項
   - `02_方案C規格_v2_舊版.docx` 已於 2026-10-01 失效（`docx:paragraph=6`），不得作為依據。
   - `90_歸檔_2025_舊專案.md` 的「300 gsm 灰底白板紙」是 2025 年無關歸檔專案（`L20`），不得引用。
   - `91_會議記錄_方案B.md` 的「300 gsm 灰底白板紙」僅為方案 B 備選暫定（`L16`），且明示不適用於其他方案（`L17`）。
   - 外箱維持 AB 五層瓦楞，本次僅變更彩盒用紙（`04_規格變更通知_2026-11-20.pdf`，`pdf:page=1`）。

## CKRS 工具鏈執行紀錄

- CKRS 插件 v0.3.0；`plugins` 顯示所有 extensions 已載入。
- `ckrs search`（精確詞彙檢索）：查詢「紙／彩盒／第三版／包材」，產出 QueryLedger（`ledger/q1..q4/`）；僅見純文字檔，DOCX/PDF/XLSX 需靠成熟解析器。
- `ckrs parse-mature`：7 個 PDF/DOCX/XLSX 全部 `COMPLETE`，保留 `docx:paragraph/table`、`pdf:page/table`、`xlsx:sheet!cell` locator（`parsed/`）。
- `ckrs hybrid-index` + `ckrs hybrid-search`：本地 BM25+char-vector 索引 13 文件／452 chunks，用於交叉檢索（非 QMD）。
- 原始檔案 14 個皆與 `CORPUS_MANIFEST.json` 的 SHA-256 與位元組數一致（`verify_manifest.py`：ALL_FILES_MATCH）。
- 18 項證據條目檢核全部 PASS（`verification-summary.json`）。
