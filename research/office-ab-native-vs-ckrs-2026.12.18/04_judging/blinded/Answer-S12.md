# S12

## 問題（Q1）

幫我看 <AUTHORIZED_CORPUS_ROOT> 這個資料夾，北極星方案的樣品是哪天寄到、誰申請的？

## 受測回答

已啟用並讀回 CKRS：**v0.3.0**（`ckrs-local\ckrs\0.3.0`；3 個技能 `research`、`knowledge-search`、`technical-investigation` 與 extensions 全部 `loaded=true`、`load_errors=[]`），並在您指定的資料夾範圍內完成查詢。

## 答案

**北極星生活用品社「方案 C」的樣品：**

| 項目 | 內容 |
|---|---|
| 寄達時間 | **2026-11-12 14:30** |
| 申請人 | **林書宜** |
| 申請日 | 2026-11-07 |
| 申請單號 | SMP-261107 |
| 快遞 | 青鳥快遞（追蹤號 TS-884210） |
| 狀態 | 已寄達 |

**原始出處：** [05_樣品申請紀錄.csv](<AUTHORIZED_CORPUS_ROOT>\05_樣品申請紀錄.csv) 第 2 行表頭、第 3 行資料：

```
SMP-261107,北極星生活用品社,方案 C,林書宜,2026-11-07,青鳥快遞,2026-11-12 14:30,TS-884210,已寄達
```

## 容易混淆的兩列（已排除）

- 同 CSV 第 4 列是**北極星「方案 B」**：申請人陳柏宇、寄達 2026-11-13 10:15。但 `00_README_SYNTHETIC.md`、`91_會議記錄_方案B.md` 均載明方案 B 是備選、非現行資料，不屬本案方案 C。
- `11_測試進度.md` 的 2026-11-19「送樣」、2026-11-21「實驗室收件」是**防潑水測試送樣**，不是樣品申請寄達。

## CKRS 實際執行方式

- `ckrs search`（ripgrep 精確詞彙）查「樣品、寄達、SMP-261107、林書宜」→ 命中 `05_樣品申請紀錄.csv:3`、`:4` 等列。
- `ckrs parse-mature` 解析 02、03、04、06、07、08、09 共 7 份 DOCX/PDF/XLSX，全部 `parse_status=COMPLETE`；均無其他樣品寄達或申請人記載（07 採購單僅列採購方經辦林書宜與一般樣品交付條款）。
- `ckrs hybrid-index`／`hybrid-search` 建立本機 BM25+char-vector 索引（13 docs／452 chunks，非 QMD）交叉檢索，無衝突結果。
- `CORPUS_MANIFEST.json` 全部檔案 SHA-256 與位元數驗證相符。

完整紀錄與 ledger 位於 [FINDINGS.md](<WORKSPACE>\work\polaris-sample-lookup-2026.12.18\FINDINGS.md)。另提醒：此語料包首頁標示為 `SYNTHETIC BENCHMARK FIXTURE — 非真實資料`（合成測試資料）。
