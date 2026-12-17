# V3 Best-Effort Research Quality Benchmark — Protocol

**Run ID**: `CKRS_BEST_EFFORT_V3_2026.12.16`
**Run date**: 2026-12-16 (Asia/Taipei)
**Mission root**: `<V3_MISSION_ROOT>` (local path redacted for repository publication)
**Staging root**: `<V3_STAGING_ROOT>` (local path redacted for repository publication)

## 1. 目的與設計轉向

本輪（V3）依使用者指示改測 **最大成果品質（best-effort research quality）**：在「一次研究指令、不設 token／時間／工具次數預算上限、不以成本或篇幅計分」的前提下，比較三個研究臂所能交付的最佳研究報告品質。

- 不把 token 用量、wall-clock 時間、工具呼叫次數、報告字數當作評分優勢或扣分項；成本資料即使出現於工件中也不參與排名。
- 相對於 V2（同語料、同題、同預算、短題型的封閉語料測試，出現天花板效應與預算干擾），V3 只凍結**一個大型開放式研究題**，允許公開網路與官方標準查證，且不設成本上限。
- V3 每個研究臂僅執行 **1 次**（n = 1 per arm）。本輪為探索性、工程鑑別用途的品質對比，**不是**統計顯著性檢定，也不是正式認證。

## 2. 三個研究臂

| 代號 | 研究臂 | 工具配置 | 執行方式 |
|---|---|---|---|
| B0 | Codex 原生研究能力 | 不使用 CKRS；使用 Codex 原生網路檢索／擷取、檔案讀取、subagent 工具 | fresh-context 子代理（Cicero，`01a27eab-7a43-7de0-8785-443096548c66`），`fork_context=false` |
| B1 | CKRS v0.2.1（已安裝版）＋ QMD v2.9.0 | 已掛載之 `created-by-me-remote/ckrs/0.2.1`（`<CODEX_HOME>/plugins/cache/.../scripts/ckrs.py`，路徑已去敏）＋ QMD 2.9.0 完整工具鏈 | fresh-context 子代理（Carver，`01a27eb9-3d17-70b0-95b3-915e8402bc7d`），`fork_context=false` |
| B2 | CKRS v0.2.2（repo candidate）＋ QMD v2.9.0 | repo `feature/ckrs-0.2.2-qmd-hardening-20261216` @ `4199fbf` 之 `plugin-dist\ckrs\scripts\ckrs.py`（含 qmd-sectionize / qmd-doctor / source_locator provenance）＋ QMD 2.9.0 | fresh-context 子代理（Curie，`01a27ed6-51c3-76a2-98b7-f88c9dfae20c`），`fork_context=false` |

共同模型：三者皆由同一 Codex 宿主與同一預設模型家族驅動；研究臂差異在於「外掛與工具鏈（或無外掛）」。

## 3. 凍結的研究題目

見 `00_protocol/QUESTION.md`（單一研究指令；主題：跨國金融科技平台 OAuth 2.0 生態之目標架構、漸進遷移與可稽核落地路線）。

要點：

- 同一份 `QUESTION.md` 逐字提供給三個研究臂；均允許本地 RFC 語料（唯讀）、公開網路與最多 2 位 read-only 子代理協助；主代理為唯一作者。
- 三臂均被要求：不計成本完成研究、證據分層、提供替代方案與反證、可執行遷移與驗收計畫、自我反查、直接輸出完整報告。

## 4. 執行與隔離

1. 每個研究臂在獨立的 fresh-context 子代理中執行，不共享其他研究臂的報告或評審 rubric。
2. 禁止事項（已寫入各臂指示）：不得讀取其他研究臂工作目錄或報告、不得讀取 `02_judging/`。
3. 工作目錄彼此分離：`staging/b1-work/` 與 `staging/b2-work/`；原始 RFC 語料唯讀共用（`CKRS_RESEARCH_BENCHMARK_V2_2026.12.16\01_corpus\docs_markdown`）。
4. 最終報告輸出到 `staging/reports/B0_native.md`、`B1_ckrs021.md`、`B2_ckrs022.md`，之後原樣複製到 `01_arm_reports/`。
5. 評分维度不包括成本、時間、工具數、字數本身；報告長度僅可因其是否增進可讀性／可用性而影響 clarity/usability 判斷。

## 5. 盲評設計

- 以固定 seed `20261216` 將三份報告隨機映射為 `Answer-A`、`Answer-B`、`Answer-C`，存於 `02_judging/blinding-map.json`（評審不可見）。
- `02_judging/blinded/Answer-*.md` 為原樣副本（不改動內容）。
- **盲化限制（誠實揭露）**：報告本文可能自我描述其研究方法／工具（例如附錄提及 CKRS 版本）；因此本輪屬「檔名／順序盲化＋評審指示忽略身分與工具來源」，非完全去識別化盲評。評審被明確告知：只評內容實質品質，不得以工具／流程／身分／篇幅長短計分。
- 評審：2 位 fresh-context 子代理（judge-1、judge-2）；每位只讀 `QUESTION.md`、`RUBRIC.json`、三份 blinded 報告，以及可唯讀查核 RFC 官方原文／本地語料；不得讀 `blinding-map.json`、其他評審輸出或研究臂工作目錄。
- 每位評審獨立輸出 `02_judging/raw/judge-N.json`（每個 Answer 的 8 項 0–4 分、理由、關鍵錯誤、優缺點、核證筆記、個人排名）。
- 評分工具：`02_judging/RUBRIC.json`（8 維度，每項 0–4，總分 32）。

## 6. 評分维度（滿分 32）

1. factual_and_normative_accuracy
2. coverage_completeness
3. architecture_depth_and_synthesis
4. evidence_and_citation_quality
5. migration_feasibility_and_actionability
6. counterevidence_tradeoffs_and_uncertainty
7. security_engineering_quality
8. clarity_executive_usability

## 7. 彙整與判讀

- 各報告以兩位評審總分平均（滿分 32）排序；同步呈現個別評審總分、維度平均、兩位評審差異 ≥2 分的維度（disagreement flags）。
- 排名若差距在個別評審差異範圍內，必須表述為「不可區分／需保留」，不得宣稱顯著勝出。
- 最終報告：`03_final_report/FULL_BENCHMARK_REPORT.md`；機器可讀摘要：`03_final_report/RESULTS_SUMMARY.json`。

## 8. 已知限制

1. 每臂 n = 1，無重複抽樣，不能推論統計顯著性或跨題目泛化。
2. 三臂使用同一模型家族，結果反映「模型＋工具鏈」整體，不單獨分離工具鏈的因果效果。
3. 題目為單一長篇 OAuth／金融科技架構題；不同題型（封閉語料、程式修補、即時資料）可能有不同排名。
4. 盲化為部分盲化（報告自述方法）；評審主觀性存在，兩位評審可能分歧。
5. 本地語料為 RFC 6749／7636／9449／9700 的 Markdown 投影；2026 最新文獻與其他 RFC 需透過公開網路查證，可能受查詢可及性影響。
6. 本輪未進行人工專家裁決；評審結果為 AI 評審之意見。

## 9. 工件清單

| 路徑（相對 mission root） | 內容 |
|---|---|
| `00_protocol/QUESTION.md` | 凍結研究題目 |
| `00_protocol/PROTOCOL.md` | 本 protocol |
| `01_arm_reports/B0_native.md` | B0 報告 |
| `01_arm_reports/B1_ckrs021.md` | B1 報告 |
| `01_arm_reports/B2_ckrs022.md` | B2 報告 |
| `02_judging/RUBRIC.json` | 評分 rubric |
| `02_judging/blinding-map.json` | 盲化映射（seed 20261216） |
| `02_judging/blinded/Answer-{A,B,C}.md` | 盲化副本 |
| `02_judging/raw/judge-1.json`, `judge-2.json` | 兩位盲評原始輸出 |
| `02_judging/judge_prompt.md` | 盲評指示（共用） |
| `03_final_report/RESULTS_SUMMARY.json` | 彙整分數與排名 |
| `03_final_report/FULL_BENCHMARK_REPORT.md` | 最終完整報告 |
| `scripts/blind.py`, `scripts/aggregate.py` | 盲化與彙整腳本 |

## 10. 執行時間線（metadata，不計分）

- 2026-12-16 19:43–19:44：建立 V3 mission root 與凍結 QUESTION/RUBRIC。
- 2026-12-16 19:44–19:59：B0 執行並完成（報告 67,945 bytes／45,019 chars）。
- 2026-12-16 20:01–20:28：B1 執行並完成（報告 138,290 bytes／90,875 chars）。
- 2026-12-16 20:31–21:07：B2 啟動、執行並完成（報告 146,013 bytes／99,250 chars）。
- 2026-12-16 21:10 前後：以 seed 20261216 完成盲化（Answer-A = B2、Answer-B = B1、Answer-C = B0，映射另存 `02_judging/blinding-map.json`）。
- 2026-12-16 21:10 起：兩位 fresh-context 盲評（judge-1、judge-2）並行評分。
- 2026-12-16 21:17：judge-2 完成並寫出 `raw/judge-2.json`。
- 2026-12-16 21:18：依使用者指示「時間過久，直接對結果進行收斂」，終止仍在執行之 judge-1（未產出 `raw/judge-1.json`），以唯一完成之盲評 judge-2 進行彙整。
- 2026-12-16 21:30 前：完成 `RESULTS_SUMMARY.json` 與 `FULL_BENCHMARK_REPORT.md`。

> 以上時間僅為執行紀錄（metadata），不參與任何評分。

## 11. 執行偏差（Deviation）

1. 原定 2 位盲評（judge-1、judge-2）；judge-1 在評分進行中被使用者指示收斂而終止，**未產出評分**。本輪實際只有 **1 位完成盲評（judge-2，自評 confidence: high）**，因此無法計算評審間差異（inter-rater disagreement），`disagreements_ge2` 為空。
2. B0/B1/B2 三個 fresh-context 子代理環境皆回報沒有可用的 native spawn／subagent 工具（B0 報告未述；B1、B2 報告之方法附錄明確載明），故三臂實際上皆為「單一主代理」完成，題目允許的「最多 2 位 read-only 子代理」未被使用。此點對三臂對稱，不構成單一臂優勢。
