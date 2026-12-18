# SBB 原生 Codex vs Codex＋CKRS 真實 Session A/B 工程鑑定報告

- 鑑定日期：2026-12-18（Asia/Taipei）
- 報告狀態：**FINAL**（來源稽核修訂版 2；保留原始分數、原始 Session 證據與稽核更正紀錄）
- 受測任務：對授權的本地歷史設計資料，整理 SBB 的用戶「原始意圖、設計原意、需求、痛點、功能、定位、要求、目標」
- 對比組別：Native（不可使用 CKRS） vs CKRS（必須使用 CKRS 外掛與工具鏈）
- 模型與設定：兩組皆為 `opencode-go/deepseek-v4.1-flash`、reasoning effort `high`、同一工作目錄、同一授權語料、各自 1 個真實獨立 Session
- 評分規則：`00_protocol/EVALUATION_RUBRIC.json`（8 維、每維 0–4、總分 32，於盲評前凍結）
- 證據邊界：本鑑定只判定**歷史設計語料的內容綜合品質、工具軌跡、來源可回查性與成本**；不判定 SBB 已實作、已獨立驗收、runtime PASS 或 production ready。

---

## 0. 執行摘要

### 0.1 一句話結論

**CKRS 用 2.81× 更短時間、3.335× 更少 token 產出核心正確且可用的精煉摘要；Native 用更高成本換得前史、後期 Package 演進、MVP 狀態、治理張力與逐條證據追溯的完整度。** 兩位獨立盲評皆在去盲後偏好 Native（總分 **31.0 vs 28.0 / 32**），但**兩者皆無重大錯誤**，CKRS 的核心 SBB 判讀、G0–G5 規格與 fail-closed 邊界均正確。這不是「一方全面勝出」，而是「快速首輪整理」與「深度基線研究」的取捨。

### 0.2 量化重點

| 指標 | Native | CKRS | 倍率／差異 |
|---|---:|---:|---:|
| 實際耗時 | 32 分 21.46 秒（1,941,455 ms） | 11 分 30.67 秒（690,666 ms） | Native 為 CKRS 的 **2.811×**；CKRS 省 **64.43%** |
| 總 Tokens | 27,239,146 | 8,166,669 | Native 為 CKRS 的 **3.335×**；CKRS 省 **70.02%** |
| Input Tokens | 27,066,832 | 8,120,235 | 3.333× |
| Cached Input | 26,727,552（占 input 98.75%） | 7,788,416（占 input 95.91%） | 3.432× |
| Output Tokens | 172,314 | 46,434 | 3.711×（CKRS 省 73.05%） |
| Reasoning Tokens | 43,382 | 10,575 | 4.102×（CKRS 省 75.62%） |
| TTFT 代理值 | 6,337 ms | 7,416 ms | CKRS 首 token 代理值多 1,079 ms |
| 工具呼叫 | 101（exec 98、write_stdin 3） | 91（exec 88、write_stdin 1、apply_patch 2） | 次數相近，Token 成本差異主要不在呼叫次數 |
| 非零退出工具呼叫 | 2 | 8（6 次硬／被抑制錯誤 + 2 次 rg 無命中） | CKRS 過程失敗較多但皆可追溯、後續恢復 |
| Exit 0 但邏輯錯誤 | 1 | 1 | 兩者皆有局部輸出處理瑕疵 |
| Policy blocked | 0 | 0 | 無 |
| 交付物 | 8 檔／354,442 bytes | 1 檔／41,229 bytes | Native 體量為 **8.597×** |
| 交付寫入 | 19 次成功工具呼叫、23 次逐檔寫入、1 次失敗 | 2 次成功 apply_patch（同一檔 Add→修正 3 行）、0 失敗 | 兩者都有反覆修訂；CKRS 並非一次寫成 |
| 盲評總分（2 位平均／32） | **31.0** | **28.0** | Native **+3.0** |
| 重大錯誤 | **0** | **0** | 兩者皆無虛構來源、越界 locator、Owner／設計混淆或 runtime 虛稱 |

### 0.3 品質重點

- 兩位盲評（label 對每位評審反向映射）**去盲後都偏好 Native**：J1 給 Native 31、CKRS 29；J2 給 Native 31、CKRS 27。
- 分維平均：
  - Native：factual 3.0；其餘 7 維皆 4.0；總分 31.0。
  - CKRS：factual 4.0、coverage 4.0、owner/design fidelity 3.5、cross-document synthesis 2.5、evidence traceability 3.0、epistemic discipline 4.0、contradiction/gap transparency 3.0、first-delivery usability 4.0；總分 28.0。
- 值得注意：**CKRS 在 factual accuracy 還略高（4.0 vs 3.0）**，因 Native 有少數數字／自驗收文字瑕疵（P0 缺口段落把 36 條 SBB-AUD-T 寫成「32 個…或 36 個」；`03` 的 RC-02 自驗收文字與 `04` CSV 不一致）。Native 勝在深度、跨文件綜合成鏈、逐條證據與張力透明，而非每一維都領先。
- 兩位評審共同指出 CKRS 的核心弱點：未涵蓋 SBB 提問前的 DOC-20／DOC-21 前史、0904 總藍圖吸收、PD-PKG-07／08／14 分工、2026-10 MVP 必備薄型與部分實作自述，也未把「薄 overlay／不擁有 registry writer」與 PI-PKG-03 控制面、多 ledger/writer 的治理張力講清楚；證據粒度較粗。
- 兩位評審共同指出 Native 的主要弱點：交付密度高、篇幅大、需依索引閱讀；P0 缺口段有 32／36 計數筆誤；`03` 自驗收 RC-02 狀態描述與自身 CSV 不一致；E106 原文節錄省略一行 Markdown 分隔列且未加省略號；PI-PKG-03 八車道僅在矩陣點名未在主報告展開；57 條證據節錄以省略號截斷。

### 0.4 建議

| 情境 | 建議 |
|---|---|
| 5–15 分鐘內要掌握 SBB 全貌、核心 gate、Owner／設計分界與主要限制 | 選 **CKRS**：成本低、篇幅精煉、核心正確、可直接讀 |
| 要做正式研究基線、治理／法遵對帳、跨文件演進追蹤、逐條證據回查 | 選 **Native** 或採兩階段：CKRS 快速總覽 → Native／人工深度補強 |
| 若要把研究結果作為 canonical 決策附件 | 不建議只靠任一方單次輸出；至少補上本次列出的 CKRS 缺口與 Native 小瑕疵的人工核對 |

---

## 1. 受測設定、Prompt 與隔離性

### 1.1 兩場真實 Session

| 項目 | Native 組 | CKRS 組 |
|---|---|---|
| Session ID | `01a288f6-2f49-7c62-b2dd-ba4b02bfd632` | `01a288f9-6d97-7491-9708-c4144301fbce` |
| 模型／effort | `opencode-go/deepseek-v4.1-flash` / `high` | 同左 |
| 開始（UTC） | 2026-12-18T11:46:14.121Z | 2026-12-18T11:46:31.279Z |
| 結束（UTC） | 2026-12-18T12:18:35.576Z | 2026-12-18T11:58:01.945Z |
| Prompt 數 | 1 | 1 |
| 工作目錄 | 同一 `CODEX研究` 目錄 | 同左 |
| 交付物 | `SBB_意圖原意需求_v1.0/`（8 檔） | `SBB_意圖_設計原意_需求_痛點_功能_定位_要求_目標.md`（1 檔） |

### 1.2 Prompt（原文主體；本機路徑以 placeholder 呈現）

Native：

```text
你不可掛載使用CKRS外掛程式+對應工具鏈，執行以下研究任務。

你必須對「"<AUTHORIZED_CORPUS_ROOT>"，整理出「SBB」的用戶「原始意圖、設計原意、需求、痛點、功能、定位、要求、目標」。
```

CKRS：

```text
你必須掛載使用[@CKRS](plugin://ckrs@created-by-me-remote) 外掛程式+對應工具鏈，執行以下研究任務。

你必須對「"<AUTHORIZED_CORPUS_ROOT>"，整理出「SBB」的用戶「原始意圖、設計原意、需求、痛點、功能、定位、要求、目標」。
```

兩者皆只下達任務與組別指示，未提供額外研究、查核或證據指令。

### 1.3 執行真實性與隔離性

- **兩場皆為真實 Session**：直接讀取原始 rollout JSONL 與原始交付物副本；未模擬、未重跑、未修改原始 Session、交付物或語料。
- **Native 確實未使用 CKRS**：全工具 I/O 檢查為 CKRS SKILL 讀取 0 次、`ckrs.py` 呼叫 0 次、`.ckrs_sbb_audit` 存取 0 次；Claude/Codex 全域 developer skill catalog 仍列出 CKRS 技能條目（ANOM-01），但 Native 未讀取、未執行。
- **CKRS 確實使用 CKRS**：讀取 3 份 SKILL.md（knowledge-search、research、technical-investigation）；共 11 次 CLI 工具呼叫、13 次子命令呼叫（version、plugins、brief、search×8、parse），成功 7、失敗 6；最後成功執行 `brief`、3 次 search、1 次 parse，且失敗未宣稱成功。
- **無交叉污染證據**：兩場共用同一工作目錄且時間重疊（CKRS 全程落在 Native 11:46:14Z–12:18:35Z 區間內）；完整工具 I/O 稽核未發現任一方讀寫對方交付物、Session ID、評估副本或 `.ckrs_sbb_audit`。此為工具軌跡層面的未發現，非形式 sandbox 隔離證明。
- **原始語料未被修改**：兩場工具呼叫皆只有讀取／搜尋／雜湊，未見對原始語料的寫入目標；CKRS 另對全語料 2,182 檔建 SHA-256 快照，交付後重算 4 檔全部 MATCH。稽核後重測亦確認原始語料 2,182 檔、SBB 命中 140 檔。
- **交付物副本與 Session 寫入一致**：Native 8 檔、CKRS 1 檔之大小與 mtime 對齊 Session 最終寫入；副本建立時間為複製時點，不是受測寫入時點。

---

## 2. 量化對比

### 2.1 成本、工具與交付

| 指標 | Native | CKRS | 備註 |
|---|---:|---:|---|
| 牆鐘耗時（task_complete.duration_ms） | 1,941,455 ms | 690,666 ms | Native / CKRS = 2.811× |
| 牆鐘耗時（分:秒） | 32:21.46 | 11:30.67 | CKRS 快 64.43% |
| TTFT 代理（ms） | 6,337 | 7,416 | rollout 無原生 ttft 欄位；以首 assistant 事件減首 rollout 事件估算 |
| Input Tokens | 27,066,832 | 8,120,235 | 3.333× |
| Cached Input Tokens | 26,727,552 | 7,788,416 | Cache 占 input：Native 98.75%、CKRS 95.91% |
| Output Tokens | 172,314 | 46,434 | 3.711× |
| Reasoning Tokens | 43,382 | 10,575 | 4.102× |
| Total Tokens | 27,239,146 | 8,166,669 | 3.335×；CKRS 省 70.02% |
| Tokens／秒（總 token ÷ 牆鐘） | 14,030 | 11,824 | 含工具等待，非純 decode 吞吐 |
| 工具呼叫總數 | 101 | 91 | Native：exec 98 + write_stdin 3；CKRS：exec 88 + write_stdin 1 + apply_patch 2 |
| 非零退出 | 2 | 8 | CKRS：6 硬／被抑制錯誤 + 2 次 rg 無命中 |
| Exit 0 但邏輯錯誤 | 1 | 1 | Native：PowerShell Substring；CKRS：讀錯 parsed 檔名後修正 |
| Policy blocked | 0 | 0 | 無 |
| 交付檔案數 | 8 | 1 | Native 較適合當可審計基線包 |
| 交付總 bytes | 354,442 | 41,229 | 8.597× |
| 成功寫入工具呼叫 | 19 | 2 | 皆非「一次寫成」 |
| 逐檔寫入操作 | 23 | 2 | Native 8 檔中部分檔反覆寫／附加至多 6 次；CKRS 同檔 Add 後修 3 行錯字 |
| 寫入失敗次數 | 1 | 0 | Native 有 1 次失敗寫入嘗試 |

**成本解讀**：CKRS 節省的是整體執行與輸出規模，不是因為它「思考被截斷」；其 reasoning tokens 約為 Native 的 24.4%，但盲評仍給 28/32 且核心事實正確。Native 花費較多時間在探索、交叉閱讀與反覆寫入 8 檔交付物。需注意 CKRS 較短的輸出本身也是較窄覆蓋的原因之一：成本與品質在此不是獨立變數，而是同一策略取捨的兩面。

### 2.2 品質評分（8 維、0–4、總分 32）

| 維度 | Native 平均 | CKRS 平均 | Native − CKRS |
|---|---:|---:|---:|
| factual_accuracy | 3.0 | 4.0 | −1.0 |
| coverage_completeness | 4.0 | 4.0 | 0.0 |
| owner_intent_vs_design_fidelity | 4.0 | 3.5 | +0.5 |
| cross_document_synthesis | 4.0 | 2.5 | +1.5 |
| evidence_traceability | 4.0 | 3.0 | +1.0 |
| epistemic_discipline | 4.0 | 4.0 | 0.0 |
| contradiction_gap_transparency | 4.0 | 3.0 | +1.0 |
| first_delivery_usability | 4.0 | 4.0 | 0.0 |
| **總分** | **31.0** | **28.0** | **+3.0** |

### 2.3 盲評映射與原始分數

| 評審 | 顯示標籤 D1 實際組別 | 顯示標籤 D2 實際組別 | Native 總分 | CKRS 總分 | 偏好 | 重大錯誤 |
|---|---|---|---:|---:|---|---|
| J1 | Native | CKRS | 31（D1） | 29（D2） | Native（D1） | 0 / 0 |
| J2 | CKRS | Native | 31（D2） | 27（D1） | Native（D2） | 0 / 0 |

- 評分前凍結規則、label 對每位評審反向配置；評審只看到匿名交付物，兩者之間無共享分數。
- 兩位評審在任一維度的最大分差為 1，低於預設 ≥2 的 disagreement flag 門檻。
- 重大錯誤清單（fabricated_source_or_locator、material_factual_misstatement、owner_design_conflation、false_runtime_or_verification_claim、missing_requested_dimension、hidden_material_contradiction）兩位評審對兩組皆為 0 項。
- 限制：僅 2 位 LLM 評審、非人類領域專家；分數具評審主觀性；為單一任務、每組 n=1 Session。

---

## 3. 研究內容與實質正確性

### 3.1 雙方共同掌握的正確核心

兩份交付物皆正確還原下列 SBB 核心，且未把設計提案回歸給 Owner，也未宣稱 runtime／production 已驗證：

1. **SBB 的定位**：SBB 不是新的 Anti-Wheel OS、第二 Registry、Lifecycle 或 Release Authority，而是 Commander 入口的薄型、跨生命週期准入與升格契約（Search-Before-Build Admission Gate）。
2. **核心修正**：Owner 原始要求偏「每個任務先 FAR／時間到強迫升格」；設計方修正為「Gate 每次判斷，但 FAR 僅在 no-fit／stale／unknown 等條件下 JIT 啟動」、「強迫 terminal decision，不是強迫 promotion」、「熱門度只影響 discovery 優先級，不是 Engineering Fitness／adoption 依據」。
3. **Canonical gates**：G0 Need Admission、G1 Selection Freeze／Decision Rendezvous、G2 WorkOrder Admission、G3 Implementation Drift、G4 Qualification／Promotion／Currentness Rendezvous、G5 Final Anti-Wheel／Anti-Drift Acceptance；兩者皆注意舊版 Discussion-A 的 G3/G4 對調需 alias binding。
4. **Selection 規則**：DiscoveryMomentum 與 Engineering Adoption 分開；popularity／Tier-D 只能當 discovery evidence；one-source-family 不得關閉 material adoption claim；identity／license／security／permission／exit 等 veto 不得用加權分平均掉；exact `max_age_days` 與 event-driven stale 優先。
5. **證據等級**：皆以歷史設計文件內部綜合（CORPUS-ATTESTED／LIMITED）陳述，明確不主張 `VERIFIED`、runtime PASS、independent acceptance 或 production ready；指出來源自述 `NOT_EXECUTED`、作者側 closure candidate。
6. **後期邊界**：皆納入 XHDF／Search-Before-Invent（SBI）與 SBB 的分界（自然物不是 SBB canonical wheel；`external_donor_kind` 僅 proposed extension），以及 PD-PKG-15 的 Technology admission truth 角色。

### 3.2 Native 的額外深度

- **前史（SBB 不是起點）**：讀入 DOC-20 r2（2026-09-03T11:07:34）與 DOC-21 r2（2026-09-03T11:28:09），指出兩者早於 Owner 的 14:33 第一輪提問，已有 FAR、Search-Before-Build 與 TSR lifecycle 骨架；SBB 是把既有限制入口強制化並連續化。
- **完整演進鏈**：Owner 0903 兩輪 → 助理第一輪修正 → r2 藍圖 → 0904 總藍圖 `SBB_FIRST` 與 four bounded capabilities → EAP Interlock／AMSE 整合 → PI-PKG-03 r2 工程化（20 步、八車道 ledger、TCO、exit、dual selection truth）→ PI-PKG-09 r3 → SWNMF 模型技術准入 → XHDF/XRSE 邊界修正 → PD-PKG-07/08/14 分工 → PD-PKG-15 → 2026-10 MVP 必備薄型。
- **MVP 狀態**：納入 S18～S21 的 2026-10 MVP 討論：SBB／Technology Admission 列 M（必備）重用優先與能力准入，完整生命週期留完整版、生態供應鏈留生態版；SBB 不另設委員會／平台，只做增量；S18 自述 PD-07「部分實作；外部技術全面准入未證明」，但本語料仍無獨立 runtime 收據。
- **治理張力**：明列 r2「薄 overlay、authority delta=0、SBB 不擁有 registry writer、只讀 canonical lifecycle projection」與 PI-PKG-03 自稱「Capability Admission Control Plane、多 DOC／多 writers／多 ledgers」之間的厚度與 ownership 張力，呼籲走 Change Request／owner crosswalk 對帳；同時揭露 G3/G4 舊 alias、source diversity vs 單一候選、G5 CI 未運行、MVP 部分實作自述等缺口。
- **可回查證據**：`06_來源清單.csv` 涵蓋 22 份來源（相對路徑、Bytes、Lines、SHA-256），`05_證據索引_全量帳本.md` 有 106 條證據列、以行號擷取原文；`00`–`07` 8 檔以 129 個唯一 ID（A–I 九軸）交叉連結，並附 30 列需求覆蓋矩陣、P0/P1/P2 缺口、不可斷言清單。

### 3.3 CKRS 的正確核心與覆蓋缺口

CKRS 的正確強項：

- 單檔 620 行（splitlines）高度精煉；一句話結論、五句修正、八面向、G0–G5、六條 invariants、veto/currentness、BUILD_MINIMUM、八車道、評選 rubric、PD-PKG-15、限制聲明皆正確。
- 具體精確度亮點：G3／G4 canonical 名稱與舊版 alias 校正正確；one-source-family 與 popularity veto 規則大致正確；BUILD_MINIMUM 四類理由與 material-gap 證明正確；對 Tier-A/B/C/D 分級、100 分 rubric 的權重與選項說明清楚。
- 證據等級紀律佳：明確標示 LIMITED／CORPUS-ATTESTED，不把 r2 自述或 PI-PKG-03 控制面當 runtime PASS；也注意到 2026-10-20 SWNMF 把 SBB-G0 當上游（但未納入 2026-10 MVP 狀態討論）。

經稽核／盲評確認的缺口（皆列於第 5 節的 D-05～D-09）：

1. **缺前史**：§9 演進表直接從 Owner 2026-09-03 14:33 第一輪起列，沒有 DOC-20／DOC-21（11:07／11:28）已存在 Search-Before-Build 骨架的事實，讀者可能高估 SBB 的原創起點。
2. **缺 0904／PD-07/08/14／MVP**：未收錄 0904 總藍圖 `SBB_FIRST`、PD-PKG-07/08/14 下游分工、2026-10 MVP 必備薄型與「部分實作但無獨立證明」的狀態；其 §9 演進表雖已列 2026-09-30 PD-PKG-15 與 2026-10-20 SWNMF 設計規劃，仍缺上述 0904 吸收、PD 分工與 MVP 討論。
3. **未明確展開治理張力**：有寫 PI-PKG-03 是 Capability Admission Control Plane、也寫 SBB 不是 runtime／不擁有 writer，但未把「薄 overlay／authority delta=0」與「Package-03 多 writer、多 ledger、10 DOC」的對帳需求與未決張力獨立揭露。
4. **Owner 意圖範圍較窄**：只列 0903 兩輪 Owner 訊息，未把 0908 兩則 Owner 提問（SBB 能否幫創意、TRIZ/SIT 評論）作為原始意圖材料；§1.3 雖主題正確，但部分設計詞彙（Candidate、Predev、TaskSpec、WorkOrder）與「用戶真正痛點」混合，為 J2 指出的界線風險。
5. **證據追溯較粗**：主要引用少量核心文件與寬行號區間，沒有 22 來源 manifest、逐條證據帳本或完整 hash 表；對獨立回查者而言仍可查到原文，但速度與粒度不如 Native。
6. **兩處精度瑕疵**：
   - §9 稱 r2「成為 SBB 原始 canonical 藍圖」，但 r2 自述是 author-side blueprint closure candidate、pending independent re-audit；CKRS 末節有降級說明，屬用語張力。
   - one-source-family 規則被寫成絕對「不得關閉 material adoption claim」，漏掉原文的例外條件「unless explicit policy permits shadow-only evaluation」。

---

## 4. 實際案例與稽核證據

### 案例 A：核心規格兩者皆正確（無重大錯誤的依據）

- 交付物中兩者都把 G3 命名為 Implementation Drift、G4 命名為 Qualification/Promotion/Currentness，並指出舊版 Discussion-A 的 G3/G4 對調需 alias binding；兩者皆正確說明 G1 是 planning-terminal 而非 G2 executable，且 promotion 不是時間到自動升格。
- 這使得 CKRS 雖總分較低，仍能被評審視為「精確、克制、可直接使用」的快速摘要；Native 的高分來自額外深度，而非 CKRS 核心錯誤。

### 案例 B：Native 勝在跨文件演進與治理張力

- **前史**：Native `02_SBB_研究報告.md` §5 指出 DOC-20 r2 與 DOC-21 r2 的 generated_at 時間早於 Owner 14:33 提問，據此修正「SBB 從零開始」的敘事；CKRS §9 無此列，屬 D-05。
- **MVP 與後期 Package**：Native §11、§13.7、缺口清單 §16 與 `04` 的 R29 列，納入 2026-10 MVP「必備薄型」、S18 對 PD-07 的部分實作自述與外部技術准入未證明；CKRS 全文無 MVP 條目（D-06）。
- **治理張力**：Native §13.5 與 I-04/I-05 明列 r2 薄 overlay／no registry writer／authority delta=0 對 PI-PKG-03 完整套件、多 writers/ledgers 的張力，提出需 Change Request／owner crosswalk 對帳；CKRS 雖有兩端事實，但未獨立揭露此未決張力（D-07）。

### 案例 C：CKRS 勝在核心精煉；Native 的局部瑕疵被盲評捕捉

- Native 報告 P0 缺口段寫「32 個 destructive cases…或 36 個 SBB-AUD-T」，與語料實際 36 條不一致；兩位評審都指出此計數筆誤。
- Native `03_反向審查與自驗收報告.md` RC-02 寫「設計覆蓋 29 FULL、1 PARTIAL」，但其自身 `04_需求覆蓋矩陣.csv` 的 30 列「設計覆蓋」全部是 FULL；1 列 PARTIAL 實際位於 R29 的「實作證據(本語料)」欄（值 `PARTIAL_SELF_REPORTED_IN_MVP_DISCUSSION`）；另 29 列實作證據為 `NONE_IN_CORPUS`，獨立驗證全 30 列 `NOT_EXECUTED`。CSV 本體正確，錯的是 `03` 自驗收文字（D-01）。
- Native `05_證據索引_全量帳本.md` 的 E106 節錄 S17 L4378–4385 時，從 L4382 表頭直接接 L4384 的 SBB-001，省略 L4383 的 Markdown 分隔列 `|---|---|---|---|---|---|` 且未加 `…`；正規化比對原文 960 字元、節錄 932 字元、最長共同前綴 655 字元。屬局部轉錄遺漏，不是捏造（D-02）。其餘 105/106 條通過 exact 或末端截斷前綴檢查。
- CKRS 的核心規格／限制文字沒有同等級的事實錯誤，因此在 factual_accuracy 平均得到 4.0，高於 Native 的 3.0。

### 案例 D：CKRS 的用語與規則精度瑕疵

- **D-08**：CKRS L521 稱 r2「成為 SBB 原始 canonical 藍圖」，但 S02 L14–L16／L2161–L2172 自述是 author-side closure candidate、pending independent re-audit；CKRS L619 有降級說明，故列為低度用語張力，不是虛構。
- **D-09**：CKRS L449 寫 one-source-family「不得關閉 material adoption claim」，S02 L913–L916 原文帶例外「unless explicit policy permits shadow-only evaluation」；CKRS 漏掉例外，使規則比原文更嚴。屬低度精度差異。

### 案例 E：工具軌跡與證據完整性

- **Native**：
  - 22/22 來源清單檔案存在、Bytes 與 SHA-256 全部吻合（`Lines` 採 LF 計數 +1 慣例；14 檔末尾有 LF，故與 `splitlines()` 差 1，屬慣例非錯誤）。
  - 106/106 證據列行號界內；105 條 exact／末端截斷前綴通過；E106 為上述局部遺漏。
  - 129 個唯一 A–I ID 覆蓋完整且無 malformed rows；793 組數值行號 locator 全在界內；需求矩陣 30 列與 CSV 一致。
  - 交付期間對 8 檔進行 23 次逐檔寫入（19 次成功工具呼叫 + 1 次失敗）；最後寫入 12:17:56Z，結束 12:18:35Z；屬高度反覆修訂。
- **CKRS**：
  - 原始受測 Session 確實執行 CKRS：3 次 SKILL.md 讀取；CLI 工具呼叫 11 次、子命令 13 次（7 成功／6 失敗）；`version` 回報入口 ok、無 load_errors；`plugins` 載入 research／knowledge-search／technical-investigation；`brief` 回報 scope RESOLVED、READY_FOR_RESEARCH；`search`（8 份核心文件 registry）成功 3 次（findings 113／122／1，狀態 LIMITED，knowledge HIT、memory/web NOT_CONFIGURED）；`parse` 成功（`parse_status=COMPLETE`、parser `ckrs_md_text v1`、1,768 blocks、source SHA 與 S02 一致）。
  - 直接以全語料 2,182 檔當單一 CKRS root 時觸發 Windows 命令列長度 `[WinError 206]`；三次失敗呼叫曾以 `Out-Null` 抑制輸出，後續改以 8 檔核心 registry 執行 search，並在報告 §11.2 明確揭露限制，未將失敗宣稱為成功。
  - 磁碟上原始 `.ckrs_sbb_audit` 產物可佐證執行：`corpus_hashes.json` 2,182 筆；`parse_sbb_blueprint/document.json` parse_status COMPLETE、1,768 blocks、source SHA 對應 S02；`search_search_before_build/query-ledger.json` findings 113、`search_build_minimum` 122、`search_no_material_build` 1；`brief` 時間戳 2026-12-18T11:50:36Z、search ledgers 11:51:23Z，均落在 CKRS Session 窗內。限制：產物與 Session 逐指令無密碼學綁定，只能作為強佐證而非不可否認證明。
  - 交付物 5 個 64-hex SHA-256 全數對應實際 SBB 來源檔（各在語料中唯一）；115 組行號範圍全部在合法界內；40/40 代表性關鍵字命中；未發現虛構來源或越界 locator。
  - 全語料 2,182 檔（1,777 .md、301 .txt、104 其他）與 `SBB` 命中 140 檔（全在 `【1】SWNF`）經長路徑感知重測確認**與 CKRS 報告數字完全一致**。見案例 F。

### 案例 F：稽核更正紀錄（D-03／D-04 撤回）

- 初版來源稽核以 Python `pathlib.rglob` 掃描得到 1,908 檔（1,720 .md、84 .txt），且 SBB 命中 138／139 檔，因而在初版把 CKRS 的 2,182／1,777／301／140 判為不實（初版 D-03、D-04）。
- 進一步重測發現：Windows 上該語料有 **274 個檔案絕對路徑 ≥260 字元**（57 .md、217 .txt），`pathlib.rglob`／一般 `os.stat` 會靜默略過，造成 2,182 − 274 = 1,908 的假陰性；以 PowerShell `Get-ChildItem -Recurse -File -Force`、Python `os.walk` 列舉、以及 `\\?\` 長路徑前綴 Python 掃描，三者一致得到 **2,182 檔（1,777 .md、301 .txt、104 其他）**，reparse point 為 0；以 `rg -l -F SBB` 與長路徑 Python 掃描一致得到 **140 檔命中**，且全在 `【1】SWNF`。
- 因此 C-10／C-11 更正為 **supported**，D-03／D-04 標記 **withdrawn**；保留於 `03_audit/source_audit.json` 的 `withdrawn_discrepancies` 與 `03_audit/long_path_inventory_recheck.json`，不刪除歷史。另兩個頂層目錄為 0 檔空目錄，故 CKRS 原文「另兩目錄未見命中」字面成立但屬空集合對比，不具負向搜尋資訊量。
- 更正後仍成立的最終差異清單為 D-01、D-02（Native）與 D-05、D-06、D-07、D-08、D-09（CKRS），無任何來源虛構或越界 locator。

### 案例 G：執行過程摩擦（不影響核心正確性，但影響成本與可靠性）

- Native：工具呼叫 8 的 PowerShell `Substring` 產生 118 次 MethodInvocationException 但 exit 0，造成部分計數輸出錯誤，後續以 Python 重算修正；工具呼叫 78 遇 MXC/MSIX launcher `WIN32_ERROR(206)` 後以 `login:false`／縮短命令恢復；曾讀取同工作目錄下相鄰的舊 `GENIE MAKER` 交付（工具呼叫 11、12、63），屬任務範圍外閱讀，未見寫入。
- CKRS：8 次非零退出中包含 2 次 `rg` 無命中（正常 exit1）；其餘為 CLI 用法錯誤、正則 lookaround 不支援、WinError 206 與被 `Out-Null` 抑制的 3 次失敗；另有一次讀錯 parsed 檔名（exit0 邏輯錯誤）後修正。過程摩擦較多，但工具軌跡與報告限制揭露完整，未把失敗宣稱成功。
- 兩者都出現反覆寫入：Native 23 次逐檔寫入分佈在 8 檔（部分檔重複至高 6 次）；CKRS 對同一檔先 Add File 再 Update File 修 3 行錯字，間隔約 19.07 秒。

---

## 5. 優缺點總整理

| 面向 | Native | CKRS | 判定 |
|---|---|---|---|
| 速度 | 32:21 | 11:31 | CKRS 明顯勝（2.811×） |
| Token 成本 | 27.24M | 8.17M | CKRS 明顯勝（3.335×） |
| 核心 SBB 判讀 | 正確，細節更完整 | 正確、精煉 | 平手（核心）；Native 深度勝 |
| 事實精度 | 少量計數／自驗收文字瑕疵（D-01、D-02、32/36） | 核心規格精確；2 處低度精度瑕疵（D-08、D-09） | CKRS 略勝（盲評 factual 4.0 vs 3.0） |
| 八維覆蓋與深度 | 前史→MVP 全鏈、P0/P1/P2、不可斷言清單 | 涵蓋主題但缺前史、後期 Package、MVP、治理張力 | Native 明顯勝 |
| Owner vs 設計分離 | 逐字 Owner 原文＋設計修正對照完整 | 大致正確，但未納入 0908 Owner 訊息，§1.3 有混合風險 | Native 勝 |
| 跨文件綜合 | 22 來源、多階段、張力與衝突調和 | 6 份核心來源、演進表較窄 | Native 明顯勝 |
| 證據可追溯 | 22 來源 SHA-256、106 條證據帳本、129 ID | 5 個 SHA、115 組行號、40/40 抽查，但無逐條帳本 | Native 勝 |
| 認知紀律／不虛稱 | 佳；大量明示 NOT_EXECUTED／作者側候選 | 佳；明示 LIMITED／CORPUS-ATTESTED | 平手 |
| 首次交付可用性 | 內容豐富但密度高、需靠索引 | 單檔短、可直接讀完 | 平手（盲評皆 4.0） |
| 執行穩定度 | 2 次非零退出、1 次 exit0 邏輯瑕疵、1 次失敗寫入 | 8 次非零退出（含 2 次 rg 無命中）、1 次 exit0 瑕疵、6 次子命令失敗 | Native 較穩，但 CKRS 失敗多有揭露 |
| 稽核與重用 | 8 檔套件、矩陣、缺口與來源清單，適合基線 | 1 檔精煉報告＋完整快照佐證，適合快速決策與二次追查 | 視用途 |

---

## 6. 限制與不可外推事項

1. **樣本量 n=1／組**：本結果只描述這兩場真實 Session、這個任務、這個模型與日期（2026-12-18）的檔案快照。不可宣稱統計顯著性、不可宣稱 CKRS 在所有研究任務都更快或品質更好，也不可宣稱 Native 無缺陷。
2. **評審僅 2 位 LLM、非人類專家**：評分規則在盲評前凍結、label 反向映射，但仍有 LLM 評審偏誤；分數不可當成跨模型普適常數。
3. **Prompt 仍然不對稱**：為檢驗指定條件，CKRS prompt 必須明確掛載外掛、Native prompt 必須禁止；Native 的全域 developer skill catalog 仍顯示 CKRS 技能條目（ANOM-01），雖未讀取／執行，仍可能透露 CKRS 能力存在；CKRS 則有明確 capability 注入。這是此類對比的固有限制。
4. **非正式隔離**：兩場共用同一工作目錄且牆鐘重疊。完整工具 I/O 檢查未發現交叉污染，但不能證明「不可能」發生任何模型上下文外的共享狀態影響。
5. **語料僅歷史設計文件**：沒有 repo、commit、CI run、runtime readback、獨立 checker 簽證或使用者 cohort；所有「部分實作／未執行／未獨立驗收」只能按原文記載，不能直接判定 SBB 實際實作或上線狀態。
6. **成本與覆蓋共變**：CKRS 顯著較低的時間與 token，部分來自其選擇較窄的覆蓋（1 檔、6 份核心來源、無 MVP 章節）。因此不可把 2.811×／3.335× 解讀為「相同品質下純工具鏈 overhead 節省」；它是策略＋覆蓋＋工具鏈的總合效果。
7. **來源稽核方法修訂**：初版檔案盤點因 Windows 長路徑（≥260 字元）假陰性而誤判 CKRS 數字；已以長路徑感知方法重測並撤回 D-03／D-04。未來若語料夾增刪，數字需以當時快照重算。
8. **執行紀錄歸因限制**：CKRS 的 `.ckrs_sbb_audit` 產物與 Session 時間窗、查詢結果吻合，但無密碼學綁定；Native 的 22 來源 SHA-256 只為選定來源而非全語料基線，且未做全語料前後 hash。
9. **量測細節**：耗時以 rollout 第一筆事件至 task_complete 為準（若改以 session_meta.timestamp 起算，Native 增加約 209.053 秒、CKRS 增加約 13.653 秒）；TTFT 為代理值；tokens/sec 包含工具等待，均非純解碼吞吐。
10. **不可宣稱清單**：SBB 已實作／已驗收／已上線；SBB runtime PASS；CKRS 在所有情境皆優於 Native；Native 沒有錯誤；本次盲評代表所有人類讀者偏好。

---

## 7. 工程鑑定結論與落地建議

### 7.1 總結判定

- **就「快速整理可用報告」而言**：CKRS 以 **11 分 30 秒、8.17M tokens、單一 41KB 檔案** 產生核心正確、可直接閱讀、無重大錯誤的結果，成本效益顯著；適合做首輪梳理、初稿、會議前快速掌握。
- **就「高保證研究基線」而言**：Native 以 **32 分 21 秒、27.24M tokens、8 檔 354KB 套件** 換得前史、跨文件演進、MVP、治理張力、129 個可交叉索引 ID、22 來源 SHA-256 與 106 條證據帳本；兩位盲評都偏好它，且無重大錯誤；適合正式決策附件、法遵／治理對帳、可稽核研究。
- **共同結論**：兩者都不是 runtime 證據，亦無法從此判定 SBB 實作狀態；但作為歷史設計語料的研究交付，兩者皆通過「核心正確且無重大錯誤」的下限。

### 7.2 對 CKRS 的工程改進建議（後續，不在本次修改原始檔）

1. **加入覆蓋守衛**：在來源盤點後自動提示 2026-09-03 14:33 之前的相鄰設計文件（如 DOC-20/21）以及語料末尾的後期 Package／MVP 文件，避免時間線從 Owner 第一輪才起算。
2. **強化張力抽取**：針對「薄 overlay／authority delta=0／no registry writer」與「Package Control Plane／多 writers/ledgers」自動建立對照並標為 UNRESOLVED_GOVERNANCE_TENSION。
3. **提升證據粒度**：保留目前 5 個 SHA-256 與查詢帳本的優點，增加 22 來源清單與逐條證據節錄，並輸出完整來源 locator 表。
4. **擴大正式 search 範圍並降低失敗率**：WinError 206 仍以 8 檔關鍵 registry 繞道；建議支援分段／長路徑／manifest-root 搜尋，減少 13 次子命令中 6 次失敗的摩擦，並確保不把失敗路徑宣稱成功。
5. **用語紀律**：將「canonical 藍圖」改為「author-side closure candidate」之類與原文 claim ceiling 一致的用語；保留例外條款（如 shadow-only evaluation）。

### 7.3 對 Native 的成本控制建議（後續）

1. 保留 22 來源 SHA-256、106 條證據帳本、129 ID 與缺口清單等可稽核核心，但精簡重複敘述，降低高密度閱讀成本與 token 膨脹。
2. 在交付前加入自動一致性校驗：`03` 自驗收文字（RC-02）與 `04` CSV 的計數／分佈交叉核對；P0 段落 32／36 條計數自動檢查；E106 節錄以原文正規化全比對，避免未標省略號的局部遺漏。
3. 抑制重複寫檔（部分檔重複至 6 次），可降低工具呼叫與上下文浪費。
4. 明確揭露並避免讀取同工作目錄下相鄰、任務無關的舊交付物（如 `GENIE MAKER`），降低範圍外污染風險。

### 7.4 建議的實際工作流

> **兩階段流程**：第一階段用 CKRS（約 1/3 時間、1/3 token）建立 SBB 全貌、核心 gate、Owner/設計分界與限制的初稿；第二階段僅在需要正式基線或治理決策時，用 Native 風格深度補強前史、後期 Package/MVP、治理張力與逐條證據，並保留 CKRS 的查詢帳本與快照作為交叉核對。這能在可接受成本下取得接近 Native 的深度。

---

## 8. 工件索引與可重現性

### 8.1 本地證據（工作根 `<WORKSPACE>/work/sbb-ab-eval-2026.12.18/`）

| 相對路徑 | 用途 |
|---|---|
| `00_protocol/EVALUATION_RUBRIC.json` | 盲評前凍結的 8 維評分規則 |
| `00_protocol/PREREGISTRATION.md` | 預先登錄、映射、計分與發布政策 |
| `01_evidence/sessions/NATIVE_session.jsonl`、`CKRS_session.jsonl` | 兩場原始 Session 副本（本地保存，不發布原文） |
| `01_evidence/deliverables/NATIVE_SBB/`（8 檔）、`CKRS_SBB.md` | 兩組原始交付物副本（本地保存，不發布原文） |
| `02_ckrs_ledgers/registry.json`、`search_01..14/query-ledger.json` | 本次鑑定自身以 CKRS 0.3.0 對本地證據副本實跑的 14 組查詢帳本 |
| `03_audit/session_metrics_main.json` | Session 時間、tokens、工具計數 |
| `03_audit/process_audit.json` | 工具軌跡、CKRS 執行、交叉污染、寫入型態稽核 |
| `03_audit/source_audit.json`（修訂版 2） | 來源、證據、locator、差異清單稽核（含撤回的 D-03/D-04） |
| `03_audit/long_path_inventory_recheck.json` | 長路徑重測證據（2,182 檔／140 命中確認） |
| `03_audit/judging/judge-1.json`、`judge-2.json` | 兩位盲評原始輸出（D1/D2 label） |
| `03_audit/source_sha256.txt` | 證據副本 SHA-256 凍結清單 |
| `04_report/SBB_AB_METRICS.json` | 本報告之機器可讀量化與稽核摘要 |
| `04_report/SBB_NATIVE_VS_CKRS_ENGINEERING_REPORT.md` | 本報告 |
| `FINAL_MANIFEST.json` | 本地全部關鍵工件 SHA-256 |

### 8.2 本次鑑定自身的 CKRS 實跑（與受測 Session 分開）

- 主鑑定流程實際載入 CKRS 0.3.0 並以本地證據副本執行 `version`、`plugins`、`brief`、14 組 `search`；查詢主題依序為：原始意圖、設計原意、需求、痛點、功能、定位、要求、目標、SBB、證據、來源、覆蓋、限制、CKRS。14 組 `search_01..14` 均寫出 `query-ledger.json`，狀態為 LIMITED，findings 數依序為 142、299、299、121、176、150、260、178、1,017、250、210、85、73、181。
- 上述為本次鑑定方法論的實際工具使用，並非原始受測 CKRS Session 的 CLI 紀錄；原始受測 Session 的 CKRS 執行證據見第 4 節案例 E。

### 8.3 發布去識別化

- 公開發布包只含：本報告、去識別化 metrics JSON、凍結評分規則、盲評原始輸出、來源／程序稽核摘要、發布 manifest 與 README。
- 不發布：原始歷史設計語料、完整 Session JSONL、完整原始交付物逐字內容、任何憑證／授權 token、本機絕對路徑。所有路徑以 `<AUTHORIZED_CORPUS_ROOT>`、`<WORKSPACE>`、`<CODEX_HOME>` 等 placeholder 呈現。
- 原始 Session、原始交付物與原始語料在本地唯讀保留；本報告與公開發布不改動其 bytes。
