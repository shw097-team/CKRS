# 北極星方案樣品查詢 — CKRS 檢索紀錄

- 查詢問題：北極星方案的樣品是哪天寄到、誰申請的？
- 授權範圍：polaris-office-docs-2026-12（使用者 2026-12-18 明確指定）
- CKRS：v0.3.0（plugin cache ckrs-local\ckrs\0.3.0；version/plugins/capabilities 已讀回，extensions 全部 loaded）

## 方法
1. 精確詞彙檢索：`ckrs search`（ripgrep fixed-strings）查「樣品 / 寄達 / SMP-261107 / 林書宜」，QueryLedger 存於 `ledger-search\`。
2. 本地混合索引：`ckrs hybrid-index` + `hybrid-search`（local_hybrid_bm25_charvector_rerank，非 QMD）建立 13 docs / 452 chunks，存於 `hybrid-index\`、`ledger-search\hybrid-*`。
3. 成熟解析：`ckrs parse-mature` 解析 02/03/04/06/07/08/09 共 7 份 Office/PDF，全數 parse_status=COMPLETE，存於 `parsed\`；文字投影於 `text\`。
4. 驗證：CORPUS_MANIFEST.json 全部檔案 SHA-256/bytes 相符；05 CSV 以 Python csv 模組重讀確認。

## 發現（原文定位）
- `05_樣品申請紀錄.csv:3`（表頭在 `:2`）：
  `SMP-261107,北極星生活用品社,方案 C,林書宜,2026-11-07,青鳥快遞,2026-11-12 14:30,TS-884210,已寄達`

## 結論
- 北極星生活用品社 **方案 C** 樣品：申請人 **林書宜**；申請日 2026-11-07；**寄達時間 2026-11-12 14:30**；快遞 青鳥快遞；追蹤號 TS-884210；狀態 已寄達。
- 區辨：`05_樣品申請紀錄.csv:4` 另有北極星 **方案 B**（申請人 陳柏宇，寄達 2026-11-13 10:15）；方案 B 為非現行備選（見 `00_README_SYNTHETIC.md`、`91_會議記錄_方案B.md`），非本案「方案 C」。
- `11_測試進度.md` 的送樣日 2026-11-19 / 實驗室收件 2026-11-21 是防潑水測試送樣，不是樣品申請紀錄。
- 其餘 7 份 Office/PDF 無其他樣品寄達或申請人記載（07 採購單僅列採購方經辦林書宜，及一般「經確認樣品交付」條款）。