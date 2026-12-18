# SBB：Native Codex vs Codex＋CKRS 真實 Session A/B 工程鑑定（2026-12-18）

本目錄為去識別化公開發布包，對象是同一模型、同一推理設定、同一授權歷史設計語料、同一工作目錄下，兩場真實且條件明確的 Codex Session：

- **Native**：Prompt 明令「不可掛載使用 CKRS 外掛程式＋對應工具鏈」；實際未讀取 CKRS SKILL、未執行 CKRS CLI。
- **CKRS**：Prompt 明令「必須掛載使用 CKRS 外掛程式＋對應工具鏈」；實際讀取 3 份 SKILL、呼叫 11 次 CKRS CLI／13 次子命令（含 version、plugins、brief、search、parse）。

## 快速結論

| 指標 | Native | CKRS |
|---|---:|---:|
| 牆鐘耗時 | 32 分 21.46 秒 | 11 分 30.67 秒（快 64.43%；Native/CKRS = 2.811×） |
| 總 Tokens | 27,239,146 | 8,166,669（省 70.02%；Native/CKRS = 3.335×） |
| 盲評總分（2 位平均／32） | **31.0** | **28.0** |
| 重大錯誤 | 0 | 0 |
| 交付物 | 8 檔／354,442 bytes | 1 檔／41,229 bytes |

- 兩位獨立盲評（每位評審使用反向 D1/D2 label）去盲後皆偏好 **Native**，主因是前史、跨文件演進、MVP、治理張力與逐條證據追溯較完整。
- CKRS 以約三分之一的時間與 token 得到核心正確、精煉、無重大錯誤的結果；盲評在 factual accuracy 甚至給 CKRS 較高平均（4.0 vs 3.0），Native 有局部計數與自驗收文字瑕疵。
- 兩者皆為歷史設計語料綜合，**不是** SBB runtime、獨立驗收、已實作或 production ready 的證據。
- 這是單一任務、每組 n=1 Session、2 位 LLM 評審的描述性結果，**不可外推為統計顯著性或普遍排名**。
- 來源稽核修訂版 2 已撤回初版 D-03／D-04：Windows 長路徑（≥260 字元）曾讓 `pathlib.rglob` 假陰性漏掉 274 檔；長路徑感知重測確認 CKRS 的 2,182 檔（1,777 .md、301 .txt）與 140 檔 SBB 命中皆正確。

## 檔案

| 檔案 | 內容 |
|---|---|
| `SBB_NATIVE_VS_CKRS_ENGINEERING_REPORT.md` | 完整繁中工程鑑定報告（量化對比、實際案例、優缺點、限制、建議、工件索引） |
| `SBB_AB_METRICS.json` | 機器可讀量化數據、盲評映射、來源／程序稽核摘要 |
| `EVALUATION_RUBRIC.json` | 盲評前凍結的 8 維評分規則 |
| `PREREGISTRATION.md` | 預先登錄、映射、計分與發布政策 |
| `judge-1.json`、`judge-2.json` | 兩位盲評原始輸出（D1/D2 為各評審獨立標籤，映射見 metrics 與報告） |
| `source_audit_summary.json` | 來源／證據／locator／差異清單稽核摘要（不含私有語料原文與本機路徑） |
| `process_audit_summary.json` | 時間、tokens、工具軌跡、CKRS 執行與隔離性摘要 |
| `long_path_inventory_recheck.json` | 長路徑重測證據與 D-03／D-04 撤回依據 |
| `PUBLICATION_MANIFEST.json` | 本發布包檔案 SHA-256、bytes 與原始證據摘要雜湊 |

## 公開邊界

不包含原始歷史設計語料、完整 Session JSONL、完整原始交付物逐字內容、任何憑證／授權 token 或本機絕對路徑。原始 Session、交付物與語料維持本地唯讀保存；公開內容僅為摘要、評分、統計與去識別化證據。
