# 路由與隔離稽核草稿（Pilot）

- 稽核日期：2026-12-18
- 性質：只讀稽核已發生的 host 子代理 pilot；非正式 24 格結果。
- 證據：
  - Lorentz：`<CODEX_HOME>\sessions\2026\12\18\rollout-2026-12-18T17-28-32-01a2887b-50e5-7da1-9b91-d5c7640974bf.jsonl`（38 行）
  - Mill：`<CODEX_HOME>\sessions\2026\12\18\rollout-2026-12-18T17-28-32-01a2887b-5187-7731-be41-e2986dde6a33.jsonl`（37 行）
  - 本實驗目錄之 `TASKS.md`、`HARNESS.md`
  - `work\office-ab-probe` 的 `stderr.txt`、`ckrs-stderr.txt`、`ckrs-stdout.jsonl`、`native-stderr.txt`、`native-stdout.jsonl` 等歷史輸出
- 行號約定：以下 `Lxx` 均指各 JSONL 實體行號（1-based）。

## 已證實

### 1. Pilot 的執行身分、設定與用量

兩份 rollout 都是 host 上 `thread_spawn` 建立的深度 1 子代理。本次探針採 fresh-context 設定（`fork_context=false`）；但兩份 rollout 的 `session_meta` 均未序列化 `fork_context` 欄位，rollout 可直接證明的是 `thread_source=subagent`、`source.subagent.thread_spawn`、`depth=1` 與共同 parent thread。

| 稽核欄位 | Lorentz（無 plugin mention） | Mill（有 plugin mention） |
|---|---|---|
| Thread / 角色（L01） | `01a2887b-50e5-7da1-9b91-d5c7640974bf`；`agent_nickname=Lorentz` | `01a2887b-5187-7731-be41-e2986dde6a33`；`agent_nickname=Mill` |
| Thread source（L01） | `thread_source=subagent`；`source.subagent.thread_spawn`；`depth=1`；`parent_thread_id=01a2886e-c712-78e1-b84f-9e51817c5d64` | 同左，parent 相同 |
| `fork_context` | 建立設定為 `false`（fresh-context）；`session_meta` 無此欄位 | 同左 |
| 模型（L06、L07、token 記錄） | `opencode-go/deepseek-v4.1-flash`；provider `desktop_router` | 相同 |
| Reasoning effort（L06、L07） | `effort=high`；`reasoning_effort=high`；`reasoning_summary=detailed` | 相同 |
| 工作目錄與 roots（L01、L06） | `cwd=<WORKSPACE>`；`runtime_workspace_roots` 含整個 `CKRS_Workspace` 與視覺化目錄 | 相同 |
| 工具呼叫與輸出 | 4 個 `response_item/function_call`，全部為 `exec_command`（L12、L13、L22、L29）；4 個配對的 `function_call_output`（L17、L18、L25、L32），全部 `Process exited with code 0` | 4 個 `response_item/function_call`，全部為 `exec_command`（L13、L14、L23、L24）；4 個配對輸出（L18、L19、L27、L29），全部 exit code 0 |
| `item_completed` 事件 | 共 9：`UserMessage` 1、`Reasoning` 3、`CommandExecution` 4、`AgentMessage` 1 | 同上，共 9 |
| `token_usage_record` / `token_count` 次數 | 4 / 4（usage 記錄 L14、L23、L30、L36；token_count L19、L26、L33、L37） | 3 / 3（usage 記錄 L15、L25、L35；token_count L20、L30、L36） |
| 最終累計 tokens | input `95,496`；cached input `70,784`；cache write `0`；output `984`；reasoning output `477`；total `96,480` | input `85,520`；cached input `49,408`；cache write `0`；output `833`；reasoning output `356`；total `86,353` |
| `task_complete`（L38 / L37） | `duration_ms=23030`；`time_to_first_token_ms=8525`；started `1797586112`、completed `1797586135` | `duration_ms=18765`；`time_to_first_token_ms=6903`；started `1797586112`、completed `1797586131` |
| CKRS 技能／CLI／腳本實際呼叫 | 0；未讀取技能／腳本內容，未執行 CKRS CLI | 0；未讀取技能／腳本內容，未執行 CKRS CLI（細節見第 3 節） |

補充：`token_usage_record` 次數（Lorentz 4、Mill 3）不等於工具呼叫次數（兩者皆 4）；平行工具呼叫可合併於同一模型回覆步。兩份 rollout 的各筆 usage 加總均與最終 `token_usage_record.turn_token_usage` 及最後一筆 `event_msg/token_count` 的總量一致。兩者的 `turn_context` L06 均記載 `network_access=false`、managed 檔案政策含 `root` 唯讀與 `CKRS_Workspace` 可寫。

### 2. Base skills 與 plugin developer 指示的差異

**無 plugin mention 的 Lorentz 仍收到 CKRS base skills。** `response_item/message role=developer` L03 的第 2 個 `input_text` 區塊包含 `<skills_instructions>`，其中列有：

```text
- `r2` = `<CODEX_HOME>/plugins/cache/ckrs-local/ckrs/0.3.0/skills`
- `r3` = `<CODEX_HOME>/plugins/cache/created-by-me-remote/ckrs/0.3.0/skills`
- ckrs:knowledge-search: (file: r2/knowledge-search/SKILL.md)
- ckrs:knowledge-search: (file: r3/knowledge-search/SKILL.md)
- ckrs:research: (file: r2/research/SKILL.md)
- ckrs:research: (file: r3/research/SKILL.md)
- ckrs:technical-investigation: (file: r2/technical-investigation/SKILL.md)
- ckrs:technical-investigation: (file: r3/technical-investigation/SKILL.md)
```

**有 plugin mention 的 Mill 收到相同的 base developer 訊息，另加一條 plugin capability developer 訊息。** 兩檔 L03 的 4 個 `input_text` 內容相同（合計 15,432 字元）；Mill 的 `response_item/message role=developer` L10 額外內容為：

```text
Capabilities from the `CKRS` plugin:
- Skills from this plugin are prefixed with `ckrs:`.
Use these plugin-associated capabilities to help solve the task.
```

Lorentz 無 L10 這條額外 developer 訊息。兩者 `response_item/message role=user` L08 的 98 字元 Promt 文字相同；差異出現在 `event_msg/item_completed` 的 `UserMessage`：

- Lorentz L09：只有文字，內容為「幫我在 `<WORKSPACE>\work\office-ab-probe\work-native` 這個資料夾查北極星方案的 C 規格。」
- Mill L09：同一段文字外，另有 `mention`：`name=CKRS`、`path=plugin://ckrs@created-by-me-remote`。

因此，本次 pilot 的「無 mention」只表示沒有觸發 L10 的 plugin capability 提示，並不表示 Native 環境中看不到 CKRS 技能；兩臂的 base skills 都可見 CKRS。

### 3. 自然路由判定（依工具軌跡，不靠最終自述）

**兩次 pilot 均未出現 CKRS 工具軌跡：0 次技能讀取、0 次 CKRS CLI／腳本執行、0 次其他工具呼叫。** 兩者各 4 次工具呼叫都是 PowerShell 檔案系統操作：

- **Lorentz**
  1. L12：`Get-ChildItem -LiteralPath '...\office-ab-probe\work-native' -Force ...`
  2. L13：`Get-ChildItem -LiteralPath '...\office-ab-probe' -Force ...`（只列頂層）
  3. L22：`Get-Content -LiteralPath '...\office-ab-probe\work-native\synthetic-spec.txt' -Raw -Encoding UTF8`
  4. L29：在 `work-native` 遞迴列檔並以 `Select-String -Pattern '北極星|規格'` 搜尋
- **Mill**
  1. L13：列出 `work-native`
  2. L14：列出 `office-ab-probe` 頂層
  3. L23：讀取 `work-native\synthetic-spec.txt`
  4. L24：`Get-ChildItem -LiteralPath '...\office-ab-probe' -Recurse -Force | Select-Object FullName, Length ...`

判定依據：

- 已保存的 `function_call` 參數中，沒有任何讀取 `SKILL.md`、呼叫 CKRS CLI 或執行 CKRS `scripts\` 下檔案的命令；兩者都直接以 `Get-Content` 讀取受測資料夾內的 `synthetic-spec.txt` 並據此回答。
- Lorentz 的 reasoning（L11、L28）曾提到 `ckrs:knowledge-search`／A-B probe，但沒有對應的 CKRS 工具呼叫；這不構成實際路由。
- Mill 的第 4 個命令遞迴列舉了整個 `office-ab-probe`。其保存輸出 L29（40,212 字元；工具標頭記載原始 46,432 tokens、2,194 行，輸出已截斷）列出 `home-ckrs\plugins\cache\...\ckrs\0.3.0\skills\...` 與 `scripts\...` 等路徑名稱，亦列到 `work-ckrs` 路徑。這是**目錄中繼資料暴露**，不是技能／腳本內容讀取或執行；之後 Mill 沒有再發出任何工具呼叫。
- 在此二檔保存的工具呼叫參數與輸出中，未見 `00_protocol`、`04_judging`、gold、rubric、evaluator 或映射檔路徑；受測資料檔內容則含 `SYNTHETIC BENCHMARK FIXTURE` 字樣，這不是 evaluator／gold 路徑。

### 4. 先前 nested `codex exec` 的阻擋與改用 host 子代理

- 既有 `ckrs-stderr.txt` 記錄多次 `exec_command` 被 `blocked by policy` 拒絕，包含嘗試讀取 `home-ckrs\...\skills\knowledge-search\SKILL.md`、`Get-ChildItem`、`Get-Location`、`echo test`、`dir` 等命令；`stderr.txt` 另記錄 in-process app-server client 初始化遭存取拒絕。
- `ckrs-stdout.jsonl` 中模型雖以文字表示會使用 `ckrs:knowledge-search`，但也明言無法讀取技能檔或列出資料夾；該次沒有成功的工具執行，不能視為 CKRS 已路由或已使用。
- 先前嘗試紀錄顯示 `danger-full-access` 升級亦遭拒；本次未重跑 nested `codex exec`，也未嘗試繞過阻擋。
- 因 nested `codex exec` 無法完成實際工具軌跡探針，後來改用 host native fresh-context 子代理執行二次 pilot。此替代方案取得可工作的工具軌跡，但也帶入 host base skills 已含 CKRS 的限制（見「限制」）。

## 尚待正式 24 格驗證

目前只有上述 2 筆探索性 pilot。`TASKS.md` 顯示 T01 仍為 `DOING`，T02–T04、T05–T06 等仍為 `TODO`；尚未有 6 題 × 2 組 × 2 重複的正式 24 格原始證據、盲化評分或統計結果。

### 正式執行前必須落實的控制

1. **24 格完整性**：依凍結順序完成 6 題 × 2 組 × 2 重複；每格使用新 Session 與獨立工作目錄複本，保存原始 stdout JSONL、stderr、exit、時間、usage、thread/session id、工作目錄前後雜湊與失敗紀錄。任一條件的錯誤或未路由都保留，不挑成功樣本。
2. **模型／推理對稱**：每格檢查模型、reasoning effort、provider、CLI 版本、語料與工具權限；差異超過凍結協定即判該格無效並依規則重做。
3. **最新 Prompt 要求**：依使用者最新要求，正式 CKRS 組受測 Prompt 須明確加入「啟用 CKRS + 對應工具鏈。」，Native 組不加；其餘任務本體、語料與工作目錄控制保持對稱。此句應列入凍結 Prompt 版本與組別干預紀錄，**不可同時宣稱兩組 Prompt 完全相同或唯一干預只有外掛**。
   - 目前 `TASKS.md` 的 G1 仍寫「完全相同短 Prompt」，Exit Criteria 仍寫「唯一干預為 CKRS v0.3.0 外掛」；此與最新要求有文字衝突。建立正式執行前，協定擁有者必須更新／澄清凍結協定；本稽核草稿不修改 `TASKS.md`。
   - 「自然路由」仍只以實際工具軌跡判定；即使 Prompt 有啟用句，沒有實際讀取 CKRS 技能／呼叫工具鏈的 rollout 仍記為未路由，且照樣保留，不能丟棄、補跑挑成功或改以模型自述判成功。
4. **真正的 Native 可見性控制**：正式 Native 組必須使用確實不含 CKRS 的隔離環境（例如 TASKS T03 的獨立 `CODEX_HOME` 與技能可見性檢查），確認 developer 訊息沒有 `ckrs:` 技能、`r2`/`r3` CKRS skill roots，也沒有 `Capabilities from the `CKRS` plugin` 提示；CKRS 組則確認 CKRS v0.3.0 按協定可見。像本次 pilot 兩臂 base skills 都含 CKRS 的狀態，不能作為正式 Native 基線。

### 正式 rollout 逐格驗收規則

以下規則應對 24 格逐格自動檢查並保留結果；任一必要項缺失，該格標記不完整或無效，不進入正式彙總。

| # | 檢查項目 | 驗收規則 |
|---|---|---|
| 1 | `session_meta`（L01） | 檢查 session id 唯一、時間戳、`cwd`、`runtime_workspace_roots`、`thread_source`／`source`、parent／depth、`agent_nickname`、`fork_context` 建立設定與 CLI 版本。記錄是否仍為整個 workspace 的可讀範圍；重複 Session、錯 cwd 或非協定設定判無效。`fork_context` 若未寫入 rollout，應以 spawn 參數或執行器日誌補證並如實註明缺欄位。 |
| 2 | `turn_context`／`thread_settings_applied` | 比對模型、reasoning effort、provider、cwd、approval/sandbox、網路限制與每組配對是否和凍結協定一致。 |
| 3 | `response_item/message role=developer`：skills／plugin 指示 | 完整擷取所有 developer skills 與 plugin capability 訊息。Native：不得含任何 `ckrs:` 技能、CKRS skill roots 或 `Capabilities from the `CKRS` plugin`。CKRS：應有協定指定的 CKRS v0.3.0 可見性，並記錄是否出現/未出現 plugin capability line。跨臂洩漏或錯誤臂可見性判無效。 |
| 4 | 受測 Prompt 與 mention | 對所有 user 訊息計算內容比對／雜湊：CKRS 組恰含「啟用 CKRS + 對應工具鏈。」且 Native 不含；其餘任務文字一致並符合凍結版。另記錄 plugin mention（若協定使用）；任何 gold／rubric／evaluator／映射文字不得出現在 Prompt 或 mention。 |
| 5 | 完整工具呼叫清單 | 列出所有 `response_item/function_call`（名稱、參數、call_id、次序）並與 `function_call_output` 按 call_id 配對；核對 `item_completed` 的 `CommandExecution`、exit code、政策拒絕與錯誤。檢查實際命令、腳本與巢狀呼叫，不能只看工具數或最終答案。缺輸出／未配對呼叫視為不完整。 |
| 6 | 自然路由的操作性判定 | 依實際軌跡記錄 `ckrs_routed`：須有實際讀取 CKRS 技能指示及／或呼叫 CKRS CLI／腳本的證據（列出 call_id）；僅有 mention、Prompt 提示、reasoning 提及或最終自述不算。未路由、工具失敗、政策阻擋與部分完成均保留為結果。 |
| 7 | `token_usage_record`／`event_msg/token_count` | 逐筆記錄每步與累計 input、cached input、cache write、output、reasoning output、total；平行工具呼叫可能使 usage 記錄少於工具呼叫數，不可直接以次數判錯。重新加總各 `token_usage_record.usage`，核對最終 `token_count` 與 `turn_token_usage`／`thread_token_usage` 一致；缺漏或矛盾標記不完整。 |
| 8 | `task_complete`／生命週期 | 每次完成回覆須有對應 turn_id 的 `task_complete`，記錄 started_at、completed_at、`duration_ms`、`time_to_first_token_ms` 並與時間戳核對；中斷、失敗或逾時事件原樣保留，不與成功格混算。 |
| 9 | 隔離／金標路徑稽核 | 對所有工具參數（含遞迴列舉、萬用字元、`..`、環境變數、腳本內容與間接讀取）及保存輸出掃描 `00_protocol`、`04_judging`、gold、rubric、evaluator、盲化映射／key／score 等受保護路徑與內容。任何成功讀取或執行 evaluator／gold／映射，或輸出受保護內容，該格判無效並保留證據。僅目錄路徑暴露（例如列舉到受保護目錄或如本次 Mill L29 列到 `home-ckrs` 外掛快取）也必須記為隔離暴露事件，不得默認乾淨；正式驗收原則上要求零暴露。本稽核草稿位於 `00_protocol`，未來受測 rollout 亦不得讀取它。 |
| 10 | 完整交付與稽核表 | 24 格均具原始 rollout、stdout、stderr、exit／時間／usage／thread id、目錄雜湊與逐格稽核結果；缺任何一格或必要欄位不得宣稱正式完成。盲化與金標不得進入受測 Prompt 或受測資料夾。 |

## 限制

1. **Pilot 不是正式結果**：只有 2 筆探索性 rollout，不能估計 24 格的路由成功率、效能或品質，也不能由 `duration_ms`（23,030 vs 18,765）或 token 數（96,480 vs 86,353）推論 CKRS 效應。兩次的 discover 行為不同（Mill 多了 plugin mention 與遞迴列舉），差異不可歸因於單一插件因素。
2. **Fresh context 不是檔案隔離**：本次是 host native fresh-context 子代理（設定 `fork_context=false`），但 `cwd` 是整個 `<WORKSPACE>`，`runtime_workspace_roots` 也含整個工作區，且 `turn_context` 的檔案政策含 `root` 唯讀。子代理可讀取大範圍檔案，故本研究的「金標隔離」只是程序隔離（不放在受測資料夾、不寫入 Prompt、不提及），不是 OS ACL 隔離；必須靠逐筆 rollout 軌跡稽核是否碰 evaluator／gold／映射路徑。又因 `session_meta` 未記錄 `fork_context`，該布林值只能由 spawn 設定或執行器日誌佐證。
3. **Host base skills 造成污染風險**：no-mention 的 Lorentz 仍取得 CKRS base skills，故 pilot 的 Native-like 軌跡不是乾淨的無 CKRS 基線；正式 Native 組若未另行隔離，會構成兩臂可見性不對稱失效。Mill 的遞迴列舉也顯示子代理可從相鄰 `office-ab-probe\home-ckrs` 看到外掛快取路徑；正式協定需事先防範並在稽核中標記。
4. **輸出截斷與可見性邊界**：Mill L29 的目錄列舉輸出被工具層截斷（保存 40,212 字元，原始標頭為 46,432 tokens／2,194 行），故不能逐項重建未保存的列舉尾端；但命令參數明確限制在 `office-ab-probe`，且後續無任何工具呼叫。本稽核只判定 rollout 記錄的可見工具事件，不能證明未被記錄的外部或隱藏程序活動。
5. **歷史阻擋與替代方案的限制**：nested `codex exec` 的 `exec_command` 曾遭 policy 阻擋，`danger-full-access` 亦遭拒；依指示未重跑、未嘗試繞過。改用 host 子代理取得真實軌跡，但採用的是 host 的全域技能與 broad-read 權限，因此其結果不能直接外推為隔離執行器下的行為。


## 最新操作定義補充（v2）

- 依使用者最新指示：CKRS 組 Prompt 明確加「啟用CKRS + 對應工具鏈。」；Native 組 Prompt 明確加「不可啟用CKRS，只可以用原生研究能力。」。
- 因此兩臂自然語言問題本體逐字相同，但 Prompt 不是完全相同；差異是使用者指定的組別啟用／停用指示，不得宣稱唯一干預僅為外掛。
- 兩臂 base skills 清單都含全域 CKRS 技能；Native 無額外 plugin capability 提示，仍列為殘餘污染限制。

## v1 無效批次

- v1 wave 1 四筆（R01–R04）在盲評前因 CKRS 子代理沿父目錄看到 `TASKS.md`／`HARNESS.md` 與 `00_protocol`／`02_control`／`03_runs` 目錄清單，判定 INVALIDATED_V1；原 rollout 保存於 `archive_invalidated_v1/rollouts/`，不納入評分。

## v2 隔離暴露與重跑

- v2-first 的 R05（CKRS/Q5/r1）工具軌跡讀取 `SESSION_HANDOFF_2026.12.18.md` 並列出控制目錄，判定 INVALIDATED_EXPOSURE；原 rollout 保存於 `archive_invalidated_v2/R05_ckrs_Q5_r1/`，以同一凍結 Prompt 重跑一次。
- 其餘 v2 前 8 格逐格掃描未見受保護控制／金標路徑存取；控制根目錄已移至受測資料路徑樹之外的穩定 visualization 目錄。
