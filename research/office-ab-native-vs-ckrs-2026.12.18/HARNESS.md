# HARNESS + LOOP

- JIT：目前僅載入 CKRS research / knowledge-search、host subagent、既有盲評與語料工具；不在 Prompt 加入任何研究或證據指令。
- HARNESS：凍結控制檔 → 每 wave 4 個獨立子代理 → 保存完整 rollout → 隔離掃描 → 關閉 → 下一 wave → 盲化 → 盲評 → 聚合 → 報告 → 雜湊驗收。
- 停止條件：24/24 有效、prompt/模型/effort 合規、無受保護控制路徑存取、原資料與 CKRS 雜湊不變、盲評 JSON 合法。
