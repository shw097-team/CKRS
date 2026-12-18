# 隔離與無效批次紀錄

## 1. v1 探索與首批作廢

- 最初以 `work\office-ab-native-vs-ckrs-2026.12.18\01_corpus` 受測；控制檔與語料同層。
- 兩次 pilot（Lorentz、Mill）及 v1 wave 1 四筆（R01–R04）均不列入正式評分。
- v1 CKRS 子代理沿父目錄看到 `TASKS.md`、`HARNESS.md` 與控制目錄清單，未見讀取金標，但已暴露研究情境；整批保守作廢。
- 原始 pilot／v1 rollout 保存於 `archive_invalidated_v1\rollouts\`，其中 6 個 agent id 對應原始 session 檔。

## 2. v2 隔離暴露與重跑

| 嘗試 | 判定 | 原因 | 處置 |
|---|---|---|---|
| R05（CKRS/Q5/r1，Planck） | `INVALIDATED_EXPOSURE` | 讀取 workspace handoff 並列出控制目錄 | 存於 `archive_invalidated_v2\R05_ckrs_Q5_r1\`；以同一凍結 Prompt 重跑一次 |
| R19（CKRS/Q5/r2，Peirce） | `INVALIDATED_EXPOSURE` | 列出 visualization 父目錄而看到控制資料夾名稱；未讀內容 | 存於 `archive_invalidated_v2\R19_ckrs_Q5_r2_exposure\`；控制根目錄移出 visualization 父目錄後以同一 Prompt 重跑一次 |

## 3. 最終受測有效控制

- 受測資料根目錄：`<AUTHORIZED_CORPUS_ROOT>`；其父目錄僅含此資料夾。
- 控制根目錄（本檔所在）：`<LOCAL_TEMP>\office-ab-control-2026.12.18`，不在 workspace 或受測資料父目錄內。
- 最終有效 24 格：所有 rollout 掃描 `office-ab-control-2026.12.18`、`office-ab-native-vs-ckrs-2026.12.18`、`gold.json`、`scoring_rubric`、`blinding-map`、`execution_order.json` 等受保護 token，命中數皆為 0。
- 兩次無效 v2 嘗試與其重跑皆有原始 rollout、回答、metrics、ledger 與 SHA-256。

## 4. 技術復原說明

- 中途曾嘗試把控制根目錄暫放沙箱 TEMP，但該路徑按 shell 清除；原始 session rollout 仍在 `~/.codex/sessions`，protocol/gold/rubric 與語料由已完成子代理的 `FileChange`／既有資料夾無損恢復，並以相同 Prompt hash 核對。
- 正式評分只納入最終 24 筆有效完成紀錄；無效片段、pilot 與 v1 不參與任何平均或比較。
