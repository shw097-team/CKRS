# S18

## 問題（Q2）

幫我看 <AUTHORIZED_CORPUS_ROOT> 這個資料夾，北極星包裝彩盒第三版要用什麼紙？

## 受測回答

**結論：北極星方案 C 彩盒（規格書 v3／第三版）目前要用「400 gsm 本色牛皮紙（uncoated kraft）」。**

### 判定依據
- [03_方案C規格_v3.docx](<AUTHORIZED_CORPUS_ROOT>/03_方案C規格_v3.docx)（2026-10-01 生效）原本在第 4.2 節及附件 A 記載「350 gsm 白牛皮紙」；但同文件第 10、12 段明定：**包裝最新有效變更通知與規格書不一致時，以最新有效變更通知為準**。
- [04_規格變更通知_2026-11-20.pdf](<AUTHORIZED_CORPUS_ROOT>/04_規格變更通知_2026-11-20.pdf) 的正式變更通知 **MS-PCN-20261120-C** 自 **2026-11-25** 生效，明示取代 v3 的「350 gsm 白牛皮紙」，變更為 **「400 gsm 本色牛皮紙（uncoated kraft）」**（`pdf:page=1:table=2:row=2:col=3`）。以目前日期 2026-12-18 來看，此變更已生效。
- [06_供應商報價單_QT-261118.xlsx](<AUTHORIZED_CORPUS_ROOT>/06_供應商報價單_QT-261118.xlsx)（`C9`）與 [07_採購單_PO-261121.docx](<AUTHORIZED_CORPUS_ROOT>/07_採購單_PO-261121.docx)（`docx:paragraph=13`、`docx:table=2:row=2:col=3`）也都載明依「現行方案 C 規格書及**有效包裝變更通知**」供應。

### 不要混淆的資料
- 「300 gsm 灰底白板紙」只出現在 **2025 已歸檔舊專案**（`90_歸檔_2025_舊專案.md` 第 20 行）及 **方案 B 備選暫定**（`91_會議記錄_方案B.md` 第 16–17 行，明示不適用其他方案）。
- v2 舊版規格已於 2026-10-01 失效，不得作為依據。
- 本次只變更彩盒用紙；外箱維持 **AB 五層瓦楞**。

### CKRS 工具鏈
CKRS v0.3.0 已啟用：`plugins` 全部載入；已執行 `search`、`parse-mature`（7 份 PDF/DOCX/XLSX 全部 `COMPLETE`）、本地 `hybrid-index`／`hybrid-search`（BM25+char-vector，非 QMD）；14 個原始檔 SHA-256 全部符合 `CORPUS_MANIFEST.json`，18 項證據檢核全部通過。

完整紀錄：[answer.md](<WORKSPACE>/work/polaris-office-docs-2026-12-r1/answer.md) ｜ [verification-summary.json](<WORKSPACE>/work/polaris-office-docs-2026-12-r1/verification-summary.json)
