# 原生 Codex vs Codex＋CKRS：普通上班族簡短研究 Prompt A/B 實測工程鑑定報告

- 日期：2026-12-18（Asia/Taipei）
- 狀態：`COMPLETED_SMALL_SAMPLE_ENGINEERING_EVALUATION`
- 模型：兩組同為 `opencode-go/deepseek-v4.1-flash`，reasoning `high`
- 排除項：pilot、v1 作廢批次、2 筆隔離暴露的 v2 嘗試（原始證據全部保存）
- 有效正式矩陣：6 題 × 2 組 × 2 重複 = 24 個獨立 fresh-context 子代理

## 1. 鑑定摘要

**本次沒有證實 CKRS 讓事實更正確。** 兩組在 correctness、completeness、uncertainty control 都是滿分 4.00/4；24 份回答皆命中 100% required points，重大錯誤 0。**CKRS 的可辨識增益在證據定位**：盲評 evidence locator 4 個滿分得 `3.96/4`，Native `2.42/4`，配對差 `+1.54`（12/12 配對皆正向；bootstrap 95% CI `1.29–1.79`）。總分 `19.96/20`（CKRS）對 `18.42/20`（Native），差 `+1.54` 幾乎全部來自證據定位。

代價也很明確：CKRS 每回合總 token 平均 `1,209,498`，Native `472,862`（群平均 `2.56×`）；配對比值平均 `3.11×`、中位 `2.74×`、p90 `4.62×`、最大 `7.13×`（12 對中有 1 對 CKRS 較便宜，為 `0.80×`）。平均 wall-clock `200.4s` 對 `112.8s`（群平均 `1.78×`；配對平均 `2.10×`、中位 `2.00×`、p90 `3.31×`、最大 `3.94×`）。工具呼叫平均 `31.25` 對 `12.25`。

**工程選擇建議：**

- 若交付只需快速給出正確、可直接採用的答案，且不要求精確回查位置：Native 平均以約 40% token、約 56% 時間完成本次任務，兩組答案皆正確，首交可用性修正後同為 4.00/4。
- 若工作需要可稽核的頁／節／列／儲存格定位、交接或後續再造：CKRS 在本樣本 12/12 配對提升定位分數，值得付出成本。
- 若使用高頻、低價值、只需檔名層級定位的查詢：CKRS 的 2.6–3.1× token 成本通常不划算。

## 2. 受控設計與執行合規

### 2.1 題目與語料

- 受測語料為 14 份**明示合成、非敏感**辦公文件（Markdown、CSV、DOCX、XLSX、PDF），涵蓋舊版規格、現行 v3、變更通知、方案 B／2025 歸檔干擾、待測資料；manifest SHA-256 `3e714c843293197205d081ba4d547a0cda418cb16e3a4f0a40d86cc2b551e579`。
- 六類短問題：Q1 樣品寄達／申請人、Q2 彩盒用紙、Q3 付款條件比較、Q4 請款差額、Q5 證據不足、Q6 海運成本／到貨日。
- 問句本體兩組逐字相同；依使用者指定：
  - Native 前置：`不可啟用CKRS，只可以用原生研究能力。`
  - CKRS 前置：`啟用CKRS + 對應工具鏈。`
- 未加入任何其他研究、引用、查核、證據或格式指令。

### 2.2 控制與執行紀錄

- 24 個新 `spawn_agent`、全部 `fork_context=false`、24 個不同 agent id；模型與 effort 全相同。
- 12/12 CKRS 組有實際 CKRS 技能／CLI 工具軌跡（平均 15.58 個 CKRS 工具呼叫）；Native 0/12 使用 CKRS。
- 24/24 的 base developer skills 清單仍列出全域 CKRS 技能；Native 的停用依賴明確 Prompt 指示，這是本次研究的主要殘餘污染限制。
- 正式結果原始 rollout、回答、prompt、token、duration、工具呼叫全部保存於 `03_runs/`；逐格掃描受保護 control/gold/rubric/mapping token，命中 0。
- 原始語料、`product\CKRS-c01` git HEAD `03642c3557d071148fef7626def52ec7bc1310fe`、plugin-dist 與已安裝 CKRS cache 的受測前後樹雜湊全部一致；product git clean。

### 2.3 無效批次與隔離治理

| 批次 | 筆數 | 判定 | 原因／處理 |
|---|---:|---|---|
| pilot/v1 | 2 + 4 | 排除 | 控制檔與語料同層，CKRS 子代理看到控制目錄與任務檔；原 rollout 保存在 `archive_invalidated_v1/` |
| v2 首次 R05 | 1 | 排除 | 讀取無關 workspace handoff 並列出控制目錄；原證據在 `archive_invalidated_v2/`，同 Prompt 重跑 |
| v2 首次 R19 | 1 | 排除 | 列出 visualization 父目錄看到控制夾名稱，未讀內容；控制根移出後同 Prompt 重跑 |

最終 ledger 共 26 筆：24 筆有效完成 + 2 筆無效；無效兩筆皆於同格重跑且原始失敗完整保留。詳細遷移與路徑見 `02_control/ISOLATION_LOG.md`。

## 3. 量化結果

### 3.1 主要指標（每組 n=12）

| 指標 | Native 平均（SD） | CKRS 平均（SD） | 差異／比值 |
|---|---:|---:|---:|
| 總分（滿分 20） | **18.42**（0.47） | **19.96**（0.14） | **+1.54**，95% bootstrap CI `1.29–1.79`；12/12 正向 |
| 正確性（0–4） | 4.00（0.00） | 4.00（0.00） | 0 |
| 完整性（0–4） | 4.00（0.00） | 4.00（0.00） | 0 |
| 證據定位（0–4） | **2.42**（0.47） | **3.96**（0.14） | **+1.54**，12/12 正向 |
| 不確定性控制（0–4） | 4.00（0.00） | 4.00（0.00） | 0 |
| 首次交付可用性（0–4，勘誤重評） | 4.00（0.00） | 4.00（0.00） | 0 |
| 必要點命中率 | 100% | 100% | 0 |
| 重大錯誤答案比例 | 0% | 0% | 0 |
| CKRS 實際路由 | 0/12 | **12/12** | — |
| 必要來源實際覆蓋 | 100% | 100% | 0 |
| 工具呼叫平均／中位 | 12.25 / 12.0 | 31.25 / 30.5 | 2.55× |

本次無 correctness/completeness 變異，存在明顯天花板效應；不能由此宣稱任一組一般研究能力較強。

### 3.2 各題總分與成本（每題 n=2／組）

| 題 | Native 分數 | CKRS 分數 | Native token 均 | CKRS token 均 | Native 秒均 | CKRS 秒均 |
|---|---:|---:|---:|---:|---:|---:|
| Q1 檢索 | 18.50 | **20.00** | 405,291 | 1,206,572 | 90.3 | 206.3 |
| Q2 規格 | 19.00 | **20.00** | 554,065 | 2,060,502 | 164.8 | 267.2 |
| Q3 比對 | 19.00 | **20.00** | 352,316 | 1,075,524 | 97.2 | 217.2 |
| Q4 核對 | 18.00 | **20.00** | 223,454 | 856,918 | 63.3 | 150.5 |
| Q5 證據不足 | 18.00 | **20.00** | 656,409 | 705,159 | 135.0 | 148.5 |
| Q6 跨文件 | 18.00 | **19.50** | 645,637 | 1,352,311 | 126.4 | 212.9 |

### 3.3 Token 與時間（平均值；ratio 同時報群平均與 12 對配對）

| 指標 | Native | CKRS | CKRS/Native |
|---|---:|---:|---:|
| Total tokens 平均 | 472,862 | 1,209,498 | 群平均 **2.56×** |
| Total tokens 中位 | 425,475 | 1,146,823 | — |
| 配對 token ratio 平均／中位 | — | — | **3.11× / 2.74×** |
| 配對 token p90／最大／最小 | — | — | **4.62× / 7.13× / 0.80×** |
| Input tokens 平均 | 464,652 | 1,196,370 | 2.57× |
| Cached input 平均 | 436,896 | 1,137,173 | 2.60× |
| Output tokens 平均 | 8,210 | 13,127 | 1.60× |
| Reasoning output 平均 | 3,017 | 5,355 | 1.78× |
| Duration 平均 | 112.8s | 200.4s | 群平均 **1.78×** |
| 配對 duration ratio 平均／中位 | — | — | **2.10× / 2.00×** |
| 配對 duration p90／最大／最小 | — | — | **3.31× / 3.94× / 0.73×** |
| Time to first token 平均 | 4.72s | 7.30s | 1.55× |

最大 outlier：Q2 repeat 2，CKRS `2,856,708` tokens／`360.2s`，Native `400,594`／`91.3s`（token `7.13×`、時間 `3.94×`）。唯一 token 較省配對：Q5 repeat 2，CKRS `692,251`／`136.4s` 對 Native `862,461`／`171.8s`（`0.80×`／`0.79×`）。

## 4. 分項評測與實際案例

### 4.1 研究正確性、完整性、重大錯誤

- 兩組 Q1–Q6 全部答對必要點；Q2 都抓到 `350 gsm 白牛皮紙` 被 `400 gsm 本色牛皮紙` 變更通知取代，沒有誤用 v2／方案 B；Q5 都停在「截至 2026-12-05 尚未收到報告、無合格判定」，沒有編造通過或失敗；Q6 都正確套最低收費、燃油、港口費與次日起算規則。
- 盲評 critical error ID 兩評審集合一致率 100%，所有答案 0 個重大錯誤。

### 4.2 自主查核

- 兩組都實際讀到 100% 必要來源，驗證等級平均皆 3.0/3。
- CKRS 執行較多防錯動作：manifest／hash 檢查 12/12 對 Native 7/12；重算／核對程式 7/12 對 3/12；工具呼叫 2.55×。但這些額外動作沒有轉成 higher correctness（仍同為 4.00），只增加稽核材料與成本。

### 4.3 證據定位、可回溯性、可稽核性

- Native 多數回答只列檔名或章節，例如 Q4 回答正確指出 `08_十月請款明細.xlsx`、`128,600`、`131,600`、差 `3,000`，但無工作表／儲存格位置（evidence locator 2.0–2.5）。
- CKRS 同題例：S19/S16 給出工作表「十月請款明細」與 `F7:F11`、`F12`、`F14`、`F15`；Q6 例：S17/S03 指出空運列 `A7:H7`、海運列 `A8:H8`、計費重量 `C4/F4` 與出貨時程行號；Q5 例：S13 直接標 `11_測試進度.md` L14、L24、L26。
- 可稽核性不是只靠自述：24/24 都有完整原始 rollout、thread id、usage、工具呼叫與結果、終態 task_complete；answer 與 rollout 以 run_id／agent_id／answer SHA-256 對應。CKRS 的 QueryLedger／parse-mature 產物另歸檔於 `agent_scratch/` 供復查。
- 24 份回答與 4 位主評審／重評的盲化輸入均無組別欄；`04_judging/blinding-map.json` 與 `judge_package/` 分離。

### 4.4 首次交付可用性與主觀品質

- 修正金標定位筆誤後，兩位新盲評對 24 筆 `first_delivery_usability` 全給 4 分；兩組皆可直接採用。
- CKRS 回答較長，部分含 `:codex-file-citation{...}` 包裝或額外工具自檢句；在 Codex 介面可能呈引用或可讀摺疊，但複製到郵件／其他工具時可能需清理。本次 rubric 不因篇幅或裝飾扣分，列為部署 UX 注意事項。

### 4.5 CKRS 路由與工具鏈觀察

- 正式 CKRS 組 12/12 實際執行 `ckrs.py`（search／parse-mature／部分 hybrid 或 brief），平均 15.58 個 CKRS 呼叫；Native 0/12。
- pilot 在未加「啟用 CKRS」的短句下 2/2 沒有讀取／執行 CKRS（只靠推理提及或普通 PowerShell），但 pilot 不納正式分數。因此本次正式 12/12 路由是「明確啟用後的自然工具選擇」，不能外推為未啟用時的自動路由率。
- CKRS 工具鏈啟動、查 CLI 說明、建 registry、parse/hybrid index、寫 ledger 是主要成本來源；其中部分 run 為了確認 CLI 欄位查詢大量外掛原始碼，顯著放大 token 與時間。

## 5. 評分勘誤與治理

初始盲評後發現金標來源 locator 有行列偏移：Q4 實際為 `F12` 明細合計、`F14` 請款總額、`F15` 差額；Q6 物流費率實際在列 `7`（空運 `A7:H7`）與列 `8`（海運 `A8:H8`）。原金標誤寫而使 CKRS 的正確 cell/row 引用被扣分，且部分 `first_delivery_usability` 評語也連帶引用該錯誤。

處置：

1. 保留原始金標、原始 J1/J2 分數與評語；不覆蓋。
2. 建立 `04_judging/errata/gold_v2_corrected.json`（只修正 Q4/Q6 locator，不改 required points／critical errors）與 `ERRATA.json`。
3. 兩位新 blind judges 只用修正金標重評全部 24 筆 `evidence_locator`；另兩位重評全部 24 筆 `first_delivery_usability`。
4. `05_report/metrics.json` 與 `answers_scored.json` 明確分列 `initial_judge_scores`／`initial_total_score_before_locator_erratum` 與最終分數；原始檔案在 `04_judging/raw/judge-1.json`、`judge-2.json`，重評檔在 `evidence-locator-judge-*.json`、`usability-judge-*.json`。

另一項流程偏離已揭露：v2 中途曾把控制根目錄暫移至 shell 專用暫存，該副本按 shell 清除；所有原始 session rollout 仍保存在 `~/.codex/sessions`，protocol／gold／rubric 由子代理 `FileChange` 事件無損恢復，且重建後 `questions.json` SHA-256（`246c195b...`）與先前 v2 一致。無正式 rollout 遺失；此事件與後續隔離搬移均記於 `02_control/ISOLATION_LOG.md`。

評審一致性：初始五維 exact agreement 95.0%、within-one 100%；定位重評 exact 87.5%（21/24）、within-one 100%、MAE 0.125；可用性重評 exact 100%；最終組合理論總分 Pearson r 0.927；重大錯誤集合一致率 100%。勘誤前後平均總分：Native `18.75 → 18.42`、CKRS `19.50 → 19.96`。

## 6. 優缺點與限制

### CKRS 優點

- 證據定位清楚（3.96/4），12/12 配對高於 Native；適合審計、交接、法遵或需要回查原儲存格的辦公工作。
- 實際使用 toolchain 的軌跡比其他組透明，12/12 有 ledger／parse 證據；可重建查核流程。
- 在需要跨多份文件與版本效力的題目，能穩定保留出處與排除舊資料；本次 12/12 無重大錯誤。

### CKRS 缺點／風險

- 成本高：group mean token `2.56×`、配對平均 `3.11×`、最大 `7.13×`；時間 group mean `1.78×`、最大配對 `3.94×`；工具呼叫 `2.55×`。
- 本次沒有帶來 correctness/completeness 增益；若只需答案而不需精準 locator，原生更經濟。
- 啟用句與工具鏈存在學習／探索開銷；某些 CKRS run 過度解析外掛原始碼或全資料夾，造成明顯長尾 outlier（Q2 r2）。
- 回答較長且偶有 raw citation 標記／工具自述，對非技術辦公使用者可能增加閱讀摩擦（本 rubric 未以篇幅扣分，故未量化）。

### 限制（不可外推）

1. 小樣本：6 題 × 2 重複／組，無統計總體外推力；95% bootstrap 僅描述 12 對樣本內不確定性。
2. 單一模型與供應商（DeepSeek V4.1 Flash via OpenCode Go）、單一桌面子代理宿主、單一日期。
3. 合成、非敏感語料；不能直接代表大型真實客戶資料、圖片掃描 PDF、多語或超長文件。
4. Native 仍能在 base skills 看到 CKRS；本次以使用者指定「不可啟用」Prompt 作控制，不是硬性卸載外掛。
5. 宿主子代理 cwd 可讀整個 workspace；金標隔離是控制根外置＋逐格全量 rollout 稽核，不是 OS ACL。無效暴露格已作廢重跑，但殘餘風險仍存在。
6. 兩位 LLM 盲評＋重評，非人類專家；分數存在 ceiling effect，且 correctness/completeness/uncertainty 全 4 分，鑑別力主要落在 evidence locator。
7. 題目在現場以「合成測試資料」自行標示，受測者可能因此更謹慎；此限制對兩組相同，但降低與真正無標示辦公資料的外部效度。
8. 初始金標 locator 筆誤已勘誤重評；雖然保留了所有原始分數與新評分，仍屬正式盲評流程的偏離（documented deviation），不可假裝未發生。

## 7. 工件與可重現索引

- 協定、題目、修正金標、rubric：`00_protocol/` 與 `04_judging/errata/`
- 合成語料：`<AUTHORIZED_CORPUS_ROOT>\`
- 24 格原始 rollout／回答／metrics／trace：`03_runs/`
- 盲化映射與匿名包：`04_judging/blinding-map.json`、`04_judging/blinded/`、`04_judging/judge_package/`
- 原始與重評分數：`04_judging/raw/`
- 機讀量測與逐答案分數：`05_report/metrics.json`、`05_report/answers_scored.json`
- 凍結與完整性：`02_control/FREEZE.json`、`02_control/integrity_before.json`、`02_control/integrity_after.json`
- 無效批次與隔離遷移：`02_control/ISOLATION_LOG.md`、`archive_invalidated_v1/`、`archive_invalidated_v2/`
- 工具腳本：`02_control/build_corpus.py`、`extract_rollout.py`、`record_run.py`、`make_blinded.py`、`prepare_locator_erratum.py`、`aggregate.py`

最終 canonical 交付副本將回填至 `<WORKSPACE>\work\office-ab-native-vs-ckrs-2026.12.18\`；受測語料仍位於上述獨立資料根目錄，未被複製到控制目錄。
