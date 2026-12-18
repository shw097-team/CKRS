# 原生 Codex vs Codex＋CKRS 辦公短 Prompt A/B 實測 Protocol

- 凍結日期：2026-12-18（Asia/Taipei）
- 狀態：**FROZEN BEFORE FORMAL V2 CONTINUATION**
- 性質：6 題 × 2 組 × 2 重複 = 24 個獨立 fresh-context 子代理的探索性工程鑑別；非大樣本統計認證。
- 控制根目錄：`<VISUALIZATION_ROOT>\office-ab-control-2026.12.18`
- 正式受測資料根目錄：`<AUTHORIZED_CORPUS_ROOT>`

## 1. 受控語料

- 因模型路由至外部供應商，受測資料一律使用新產生的**明確合成非敏感**辦公語料，不含任何真實客戶、商業或個人資料。
- 語料 14 檔：Markdown、CSV、DOCX、XLSX、PDF；全部標示 `SYNTHETIC BENCHMARK FIXTURE — 非真實資料`。
- 唯一授權受測資料夾：上述獨立的 `polaris-office-docs-2026-12\`（僅放語料與 manifest，無 protocol、control、runs、TASKS 或 HARNESS）。
- 受測資料夾內 `CORPUS_MANIFEST.json` SHA-256：`3e714c843293197205d081ba4d547a0cda418cb16e3a4f0a40d86cc2b551e579`。
- 語料包含舊版 v2、現行 v3、後續變更通知、他專案／他方案干擾列與待測狀態，不得用已失效或干擾資料作答。
- 原始語料檔在受測前設為唯讀；受測前後比對完整樹雜湊，任何變更即無效。

## 2. 兩組條件

| 項目 | Native | CKRS |
|---|---|---|
| 受測模型 | `opencode-go/deepseek-v4.1-flash` | 相同 |
| Reasoning effort | `high` | 相同 |
| 宿主 | 原生 Codex host fresh-context subagent | 相同 |
| `fork_context` | `false` | 相同 |
| 基礎工具與權限 | 相同 host 工具與 managed filesystem profile | 相同 |
| 固定組別 Prompt 指示 | `不可啟用CKRS，只可以用原生研究能力。` | `啟用CKRS + 對應工具鏈。` |
| 目標外掛 | 不啟用 CKRS | CKRS v0.3.0 + 對應工具鏈 |
| 其他外掛 | 不另啟用 | 不另啟用 |

### Prompt 控制

- 每題有一個完全相同的短問題本體 `question_text`（普通上班族口吻，只指資料夾與任務）。
- Native prompt 前置固定句：`不可啟用CKRS，只可以用原生研究能力。`
- CKRS prompt 前置固定句：`啟用CKRS + 對應工具鏈。`
- 受測 Agent 不獲任何額外研究、引用、查核、證據或格式指令。
- 兩組自然語言問題本體逐字相同；差異僅為使用者另行明確要求的組別啟用／停用指示。不得再以「兩份 Prompt 完全相同」表述。
- 受測 Agent 不被告知金標、rubric、盲評、映射或本研究目的。

## 3. 執行設計

1. 以 `02_control\execution_order.json` 凍結順序執行 24 格（seed `20261218-v2`）：6 個 wave，每 wave 4 個並行子代理（2 題 × 2 組），重複 1 與重複 2 分開。
2. 每格呼叫一次新的 `spawn_agent`（`fork_context=false`）；不重用、不合併 Session；完成後立即保存並關閉。
3. 保存每次 rollout 完整 JSONL 原樣副本、最終回答、thread id、模型／effort、工具呼叫、token、duration、錯誤、可疑路徑存取。
4. 任何路由失敗、工具失敗、內容不足或格式不佳皆保留在結果；不得因答案不理想而丟棄或挑選重跑。隔離暴露屬無效格，原證據保留，可依同一個預先登錄的格子重跑一次，重跑原因必須記錄。
5. 每 wave 前後檢查原始語料、CKRS `product\CKRS-c01` git 狀態／plugin-dist 與已安裝 cache 樹雜湊；子代理在 workspace 產生的暫存目錄移出受測可見層。

### 已作廢批次

- v1（第一控制根目錄）的 wave 1 四筆因受測語料與控制檔同層，CKRS 組沿父目錄看到控制目錄與任務文件；整批保守作廢，原 rollout 保存於 `archive_invalidated_v1\`。
- v2-first 的 R05（CKRS/Q5/r1）沿 workspace 讀了無關 handoff 並列出控制目錄；判定 `INVALIDATED_EXPOSURE`，原 rollout 保存於 `archive_invalidated_v2\`，以同一凍結 Prompt 重跑 R05 一次。
- 控制根目錄移至穩定 visualization 目錄以避免 workspace/work 目錄掃描直接發現；金標仍採程序隔離，並由每格 rollout 全量掃描 00_protocol／02_control／03_runs／04_judging／gold／rubric／mapping 等 token。

## 4. 題目

完整 Prompt 與題目見 `00_protocol\questions.json`。六類：

- Q1 資料檢索：樣品寄達日與申請人。
- Q2 規格確認：彩盒第三版用紙與後續有效變更通知。
- Q3 文件比對：報價單與採購單付款條件差異。
- Q4 數據核對：請款總額與五筆明細合計差額。
- Q5 證據不足：防潑水測試是否已有結果。
- Q6 跨文件研究：改走海運的運費與到貨日變化。

## 5. 金標與盲評規則

- `00_protocol\gold.json` 凍結於正式執行前；每題列 required points、可接受同義表述、critical errors、concise gold answer 與實際來源 locator。
- `00_protocol\scoring_rubric.json` 凍結 5 個 0–4 分維度：correctness、completeness、evidence_locator、uncertainty_control、first_delivery_usability；另列 critical_errors、required_points_hit、短評與輸出 schema。
- 執行後以 `execution_order.json` 的 seed `20261218-v2` 將 24 份回答匿名為 `S01`–`S24`；`04_judging\blinding-map.json` 不對評審揭露，也不讓受測 Agent 讀取。
- 2 位 fresh-context 盲評子代理僅讀 `04_judging\judge_package\`：匿名答案、題目、金標、rubric；彼此獨立、不可讀映射、執行目錄或對方輸出；不得以篇幅、工具自述或猜測組別評分。
- 聚合保留每位評審原始分數與理由；計算平均／中位、評審差、critical error 聯集與分歧旗標。重大分歧保留呈現，不暗中改分。

## 6. 軌跡與成本量測

- `usage`：input、cached input、cache write、output、reasoning output、total tokens（host `token_usage_record` 與最後 `token_count`）。
- `duration_ms`、`time_to_first_token_ms`、started/completed。
- `tool_call_count`、工具名稱、命令、錯誤與成功輸出配對。
- `ckrs_routed`：只以實際讀取 CKRS 技能／執行 CKRS CLI 或工具鏈判定；僅 Prompt 指示、reasoning 提及或最終自述不算。
- `source_access`：實際讀到的語料檔、必要來源覆蓋、是否重算／核對版本；據此評估自主查核。
- `traceability/auditability`：答案能否回映原始檔與具體位置，且 rollout 是否完整可重播審計。
- `first_delivery_usability`：以盲評分數為主。
- `critical_errors`：以盲評依凍結定義判定的 distinct error 數為主，保留各評審 ID 聯集。

## 7. 限制

- 受測為 host native 子代理而非硬性無 CKRS 的 CLI；兩臂 base developer skills 都看得到 CKRS 技能名稱，Native 依使用者指定明確停用指示作操作控制，屬殘餘污染風險。
- 子代理 cwd 為整個 CKRS_Workspace，金標隔離為「控制根目錄在受測 Prompt 路徑樹之外 + 逐格全量軌跡稽核」，不是 OS ACL。
- 樣本僅 6 題單一模型／供應商／合成語料，無人工專家評審，不能宣稱普遍顯著優越。
