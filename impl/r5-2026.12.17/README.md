# CKRS r5 Implementation Projection (2026-12-17)

本目錄是 CKRS_AMBP r5 升級施工的公開紅化交付摘要；不含憑證、私有核准、
formal root、完整私有 evidence、私有本機路徑或 approvals。

## 狀態

- AMBP r5 bundle digest：`04a02a9e62cb3bdc2524cfe421c8457456f18ef8aeed8c001f19029cc6d05b06`
- AMBP r5 subject：`b6b70fe68baf128310c9e2083afb4b21f03824a219840ca4063645574f26580b`
- 產品版本：`0.3.0`
- 產品程式分支：`impl/r5-product-2026.12.17`（commit `2b02b815fd1f6ee241e10502f0cca16eae5b5f58`、tree `1775e2cd6e2d4b94dfd059b908c49d86d1cbae33`）
- 對齊 baseline：v0.2.2 `4199fbfa08798239558e86c3fbb408e0edd76b64`
- 施工：C01–C09 `APPLIED`；gate `READY`、next task `C10`
- C10：`PENDING_EXTERNAL_RECEIPTS`；需要外部 fresh/foreign `CKRS_REVIEW_RECEIPT` 與
  exact-set receipts 綁定最終產品 tree；Maker 不得自簽
- `product_acceptance=NOT_RUN`、`g05_g08=NOT_RUN`、release `NOT_APPLICABLE`

## 升級內容

- 同步 r5 OpenSpec／64 cases／verifier，實作 r5 契約：
  operator-fed intake 隔離、來源品質宣告、四軸 claim evidence、
  `DirectU1GetReceipt` 與 raw 捕獲單次綁定、成本軌、research evaluation 契約。
- R1 OIDC 條件式 MAY 選項補齊並有逐行 citations 驗證。
- QMD 查詢 deadline 以暫存檔重導向、逾時非同步終止程序樹、bounded lexical fallback；
  不等待繼承管道，不宣 hybrid pass。
- 軟預算 extension 需 `approval_provenance=OWNER_APPROVAL`、`approval_ref`、
  正規 ISO-8601 TTL 到期檢查與 scope 綁定；過期／錯 scope／缺 provenance fail-closed。
- 評測與證據驗證拒絕 NaN/Infinity、malformed schema、未受限 embedded `raw_root`、
  reparse path、跨來源重用 receipt/raw。

## 本地驗證

- r5 contract target：`15 passed`
- product regression（排除刻意獨立的 fixture 專案）：`94 passed`
- `verify_ambp`：`PASS`，17 checks
- `verify_ambp --selftest`：`PASS`，33 negative cases
- `construction_entry`：`READY`，next `C10`，completed `C01..C09`
- formal root referenced artifacts：`288`，missing `0`，mismatch `0`
- AMBP r5 pre-upgrade backup：`202` files，missing/mismatch `0`
- 最終 fresh-context closure 複審：`ACCEPT`（P0=0／P1=0／P2=0；屬本地 closure 複審，非 C10 外部 receipt）


詳細機器摘要見 `verification-summary.json`，逐檔摘要見 `SHA256SUMS.json`。

## 邊界

- 未修改凍結 AMBP subject/spec/cases/expected/bundle/DAG。
- 未修改 PA-ASES 本體。
- 未宣產品驗收、G05–G08、正式 release、C10 完成或獨立資格。
- 所有本機 Python／測試／子程序皆以隱藏視窗背景模式執行。
