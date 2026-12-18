from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_rollout import find_rollout, parse_rollout  # noqa: E402


ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "03_runs" / "run_ledger.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--qid", required=True)
    ap.add_argument("--arm", required=True, choices=["native", "ckrs"])
    ap.add_argument("--repeat", required=True, type=int)
    ap.add_argument("--agent-id", required=True)
    ap.add_argument("--wave", required=True, type=int)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--spawned-at-utc", default="")
    args = ap.parse_args()

    run_dir = ROOT / "03_runs" / f"{args.run_id}_{args.arm}_{args.qid}_r{args.repeat}"
    run_dir.mkdir(parents=True, exist_ok=True)
    rollout_src = find_rollout(args.agent_id)
    rollout_dst = run_dir / "rollout.jsonl"
    shutil.copy2(rollout_src, rollout_dst)
    parsed = parse_rollout(rollout_dst)
    (run_dir / "answer.txt").write_text(parsed["answer"] + "\n", encoding="utf-8")
    (run_dir / "prompt.txt").write_text(args.prompt + "\n", encoding="utf-8")
    (run_dir / "metrics.json").write_text(
        json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (run_dir / "trace_summary.json").write_text(
        json.dumps(
            {
                "run_id": args.run_id,
                "agent_id": args.agent_id,
                "rollout_source": str(rollout_src),
                "rollout_sha256": parsed["rollout_sha256"],
                "tool_calls": parsed["tool_calls"],
                "ckrs_tool_evidence": parsed["ckrs_tool_evidence"],
                "suspicious_access_heuristic": parsed["suspicious_access_heuristic"],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    rec = {
        "run_id": args.run_id,
        "wave": args.wave,
        "qid": args.qid,
        "arm": args.arm,
        "repeat": args.repeat,
        "agent_id": args.agent_id,
        "spawned_at_utc": args.spawned_at_utc,
        "archived_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "completed" if parsed["answer"] else "failed_no_answer",
        "run_dir": str(run_dir),
        "prompt": args.prompt,
        "prompt_sha256": __import__("hashlib").sha256(args.prompt.encode("utf-8")).hexdigest(),
        "rollout_source": str(rollout_src),
        "rollout_sha256": parsed["rollout_sha256"],
        "rollout_bytes": parsed["rollout_bytes"],
        "model": (parsed["turn_context"] or {}).get("model"),
        "effort": (parsed["turn_context"] or {}).get("effort"),
        "developer_ckrs_plugin_instruction": parsed["developer_ckrs_plugin_instruction"],
        "base_skill_list_contains_ckrs": parsed["base_skill_list_contains_ckrs"],
        "tool_call_count": parsed["tool_call_count"],
        "ckrs_routed": parsed["ckrs_routed"],
        "usage": parsed["usage"],
        "duration_ms": (parsed["task_complete"] or {}).get("duration_ms"),
        "time_to_first_token_ms": (parsed["task_complete"] or {}).get("time_to_first_token_ms"),
        "suspicious_access_count": len(parsed["suspicious_access_heuristic"]),
        "answer_sha256": __import__("hashlib").sha256(parsed["answer"].encode("utf-8")).hexdigest(),
        "answer_chars": len(parsed["answer"]),
    }
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
