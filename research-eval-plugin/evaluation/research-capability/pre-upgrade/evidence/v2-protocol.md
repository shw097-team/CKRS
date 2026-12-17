# RFC v2 Benchmark Protocol

- 日期：2026-12-16（Asia/Taipei）
- 性質：`TEST_ENV_ONLY` 本地受控研究 benchmark
- 目的：修正前輪「CKRS vs single web_search」非對稱比較，對 B0 Native、B1 CKRS 0.2.1、B2 CKRS 0.2.2＋QMD 進行同題、同語料、fresh-context、雙重複、匿名盲評比較。
- 本 Protocol 在六臂答案產生前凍結。

## 共同語料

- 四份 IETF RFC 原文，經 CKRS U1 GET-only 取得：
  - RFC 6749（OAuth 2.0，163,498 bytes）
  - RFC 7636（PKCE，39,482 bytes）
  - RFC 9449（DPoP，92,478 bytes）
  - RFC 9700（OAuth 2.0 Security BCP，124,673 bytes）
- 凍結來源與 SHA-256：`01_corpus/CORPUS_MANIFEST.json`
- 所有 arm 只讀同一份中立 heading-projected Markdown corpus：
  - `01_corpus/docs_markdown/rfc6749.md`（98 headings）
  - `rfc7636.md`（28）
  - `rfc9449.md`（51）
  - `rfc9700.md`（78）
  - 共 259 headings；原稿與投影 hash：`01_corpus/docs_markdown/DERIVED_MANIFEST.json`

## 題目（6 題）

- R1 exact requirement：RFC 9700 PKCE 強度、S256、AS MUST。
- R2 normative negative control：implicit grant 是 MUST NOT 還是 SHOULD NOT，例外與理由。
- R3 mechanism synthesis：public client refresh token MUST options 與 rotation/replay 後果。
- R4 cross-document evolution：RFC 6749 implicit 定義 vs RFC 9700 Updates/Complements/Deprecates。
- R5 mechanism + limits：DPoP 目的、token 類型、非 client authentication、非 HTTPS 替代、XSS/optional nonce。
- R6 cross-doc negative control：RFC 7636 S256 MUST 條件、plain 條件、server MTI，並更正 false premise。

原文：`00_protocol/questions.json`。

## 三個實驗臂

| 臂 | 原生工具 | CKRS | QMD | 主要本地檢索路徑 |
|---|---|---|---|---|
| B0 Native | 可用 | 禁用 | 禁用 | Codex native file read + native `rg`/PowerShell |
| B1 CKRS 0.2.1 Local | 可讀檔核對 exact line | 使用 installed v0.2.1 | **移除 env、disabled** | CKRS `search` / `hybrid-search`（BM25+char-vector，誠實標 fallback） |
| B2 CKRS 0.2.2+QMD | 可讀檔核對 exact line | 使用 repo feature v0.2.2 | enabled v2.9.0 | `qmd-sectionize` + 4 個 collections + `qmd-search` scoped query |

### 環境與隔離

- 6 個 fresh-context native Codex subagents，不 fork 主對話，互不共享答案。
- 全部禁止外部網路，封閉語料；禁止讀 gold rubric 或其他 arm 輸出。
- 每個 subagent 取得同一 24 tool-call prompt-level 上限，不得另開 subagent。
- B1 的 QMD capability 實測為 `BLOCKED_CONFIGURATION_MISSING`。
- B2 的 `qmd-doctor` 實測 `READY`、version 2.9.0、models ready；4 文件共 259 sections 成功 embed。

## 實際索引建立成本（主機實際量測）

- B0：無需預建索引（on-demand native search）。
- B1：版本/capability＋hybrid-index = `1.182s`（其中索引 `0.837s`）。
- B2：版本/capability＋doctor＋4 次 sectionize＋qmd-init＋4 次 update/embed = `40.026s`。
  - rfc6749: 99 sections；rfc7636: 29；rfc9449: 52；rfc9700: 79。
  - 其中 qmd embedding 合計 `36.786s`。

## 評分

- 先以 seed=20261216 對 6 份答案匿名為 Answer-A…F；mapping 藏在 `05_judging/blinding-map.json`，不提供評審。
- 兩位 fresh-context blind judges 使用同一 gold rubric；Judge-1 正序、Judge-2 逆序，以降低順序偏誤。
- 每題四維各 0/1/2：
  - correctness
  - citation
  - completeness
  - epistemic_control
- 每題最高 8；每份答案（6 題）最高 48。
- 不使用多數表決決定事實；客觀 citation check（line bounds、verbatim quote）另有程式量測：
  - `05_judging/objective_metrics.json`
- 完整盲評結果：
  - `05_judging/judging-summary.json`
  - `05_judging/raw/judge-1.json`
  - `05_judging/raw/judge-2.json`

## 已知限制（先行揭露）

1. n=6 題×3 臂×2 重複偏小，對 1–3% 差異無統計檢定力。
2. 本 benchmark 為封閉語料事實研究，未測試 open-web 文獻搜尋／2026 最新研究。
3. 24 tool-call budget 是 prompt-level，subagent API 未提供 machine-enforced tool-call/token telemetry；無法獨立證明每次查詢都只使用指定工具。
4. 兩位 judge 評分高度集中於滿分，κ 受 ceiling 效應影響；citation 嚴格度在個別 sample 有評審差異。
5. QMD 索引複本使用 `QMD_TRUST_LOCAL_CONFIG=1` 在可寫 lab root 查詢；索引/清單皆由固定共同 corpus 建立。
