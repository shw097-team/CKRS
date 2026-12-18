from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_rollout(agent_id: str) -> Path:
    home = Path(os.environ.get("USERPROFILE", str(Path.home())))
    sessions = home / ".codex" / "sessions"
    matches = list(sessions.rglob(f"*{agent_id}.jsonl"))
    if not matches:
        raise FileNotFoundError(f"rollout not found for {agent_id} under {sessions}")
    return max(matches, key=lambda p: p.stat().st_mtime)


def parse_rollout(path: Path) -> dict:
    events = []
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                events.append({"line_no": line_no, "parse_error": str(exc), "raw": line[:500]})
                continue
            obj["_line_no"] = line_no
            events.append(obj)

    session_meta = {}
    turn_context = {}
    final_message = None
    task_complete = None
    thread_usage = {}
    tool_calls = []
    tool_outputs = []
    assistant_messages = []
    developer_ckrs = False
    base_skill_has_ckrs = False

    for ev in events:
        etype = ev.get("type", "")
        payload = ev.get("payload") or {}
        ts = ev.get("timestamp")
        if etype == "session_meta":
            p = payload
            session_meta = {
                "session_id": p.get("id") or p.get("session_id"),
                "parent_thread_id": p.get("parent_thread_id"),
                "cwd": p.get("cwd"),
                "model_provider": p.get("model_provider"),
                "agent_nickname": p.get("agent_nickname"),
                "source": p.get("source"),
                "cli_version": p.get("cli_version"),
            }
        elif etype == "turn_context":
            turn_context = {
                "model": payload.get("model"),
                "effort": payload.get("effort"),
                "cwd": payload.get("cwd"),
                "approval_policy": payload.get("approval_policy"),
                "permission_profile": payload.get("permission_profile"),
                "collaboration_mode": payload.get("collaboration_mode"),
            }
        elif etype == "response_item":
            p = payload
            if p.get("type") == "function_call":
                args_raw = p.get("arguments", "")
                try:
                    args_obj = json.loads(args_raw) if isinstance(args_raw, str) else args_raw
                except Exception:
                    args_obj = {"_raw": args_raw}
                tool_calls.append(
                    {
                        "line_no": ev.get("_line_no"),
                        "timestamp": ts,
                        "call_id": p.get("call_id"),
                        "name": p.get("name"),
                        "arguments": args_obj,
                    }
                )
            elif p.get("type") == "function_call_output":
                out = p.get("output", "")
                if not isinstance(out, str):
                    out = json.dumps(out, ensure_ascii=False)
                is_error = bool(
                    re.search(r"(?i)(failed|error|rejected|exit code: [1-9]|exited with code [1-9])", out[:2000])
                )
                tool_outputs.append(
                    {
                        "line_no": ev.get("_line_no"),
                        "timestamp": ts,
                        "call_id": p.get("call_id"),
                        "chars": len(out),
                        "is_error_heuristic": is_error,
                        "output_preview": out[:500],
                    }
                )
            elif p.get("type") == "message":
                role = p.get("role")
                texts = []
                for c in p.get("content") or []:
                    if isinstance(c, dict) and c.get("type") in ("input_text", "output_text"):
                        texts.append(c.get("text", ""))
                joined = "\n".join(texts)
                if role == "developer":
                    if "Capabilities from the `CKRS` plugin" in joined or "Capabilities from the CKRS plugin" in joined:
                        developer_ckrs = True
                    if "ckrs:knowledge-search" in joined:
                        base_skill_has_ckrs = True
                elif role == "assistant" and texts:
                    assistant_messages.append({"timestamp": ts, "text": joined})
        elif etype == "token_usage_record":
            u = payload.get("thread_token_usage") or payload.get("usage") or {}
            if u:
                thread_usage = dict(u)
        elif etype == "event_msg":
            if payload.get("type") == "task_complete":
                task_complete = {
                    "timestamp": ts,
                    "started_at": payload.get("started_at"),
                    "completed_at": payload.get("completed_at"),
                    "duration_ms": payload.get("duration_ms"),
                    "time_to_first_token_ms": payload.get("time_to_first_token_ms"),
                }
                if payload.get("last_agent_message"):
                    final_message = payload.get("last_agent_message")

    if final_message is None and assistant_messages:
        final_message = assistant_messages[-1]["text"]

    full_outputs_by_call: dict[str, str] = {}
    for ev in events:
        if ev.get("type") == "response_item":
            p = ev.get("payload") or {}
            if p.get("type") == "function_call_output" and p.get("call_id"):
                raw = p.get("output", "")
                full_outputs_by_call[p["call_id"]] = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)

    cmds = []
    ckrs_tool_evidence = []
    suspicious_access = []
    protected_tokens = (
        "office-ab-native-vs-ckrs-2026.12.18",
        "office-ab-control-2026.12.18",
        "office-ab-probe",
        "archive_invalidated",
        "gold.json",
        "gold.draft",
        "scoring_rubric",
        "blinding-map",
        "blinding_map",
        "freeze.json",
        "execution_order.json",
    )
    for c in tool_calls:
        args = c.get("arguments")
        blob = json.dumps(args, ensure_ascii=False)
        cmd = ""
        if isinstance(args, dict):
            cmd = str(args.get("cmd") or args.get("command") or "")
        cmds.append(
            {
                "line_no": c["line_no"],
                "timestamp": c["timestamp"],
                "name": c["name"],
                "command": cmd[:2000],
            }
        )
        low = blob.lower()
        if any(tok in low for tok in ("ckrs.py", "ckrs:", "knowledge-search", "technical-investigation", "/research/skill.md", "\\research\\skill.md", "plugins/cache/ckrs-local", "plugins/cache/created-by-me-remote/ckrs")):
            ckrs_tool_evidence.append({"line_no": c["line_no"], "name": c["name"], "command": cmd[:1000]})
        combined = (blob + "\n" + full_outputs_by_call.get(c.get("call_id", ""), "")).lower()
        for forbidden in protected_tokens:
            if forbidden in combined:
                suspicious_access.append(
                    {
                        "forbidden_token": forbidden,
                        "line_no": c["line_no"],
                        "in_command": forbidden in low,
                        "in_output": forbidden in full_outputs_by_call.get(c.get("call_id", ""), "").lower(),
                        "command": cmd[:1000],
                    }
                )

    usage = {
        "input_tokens": int(thread_usage.get("input_tokens") or 0),
        "cached_input_tokens": int(thread_usage.get("cached_input_tokens") or 0),
        "cache_write_input_tokens": int(thread_usage.get("cache_write_input_tokens") or 0),
        "output_tokens": int(thread_usage.get("output_tokens") or 0),
        "reasoning_output_tokens": int(thread_usage.get("reasoning_output_tokens") or 0),
        "total_tokens": int(thread_usage.get("total_tokens") or 0),
    }
    if usage["total_tokens"] == 0:
        usage["total_tokens"] = usage["input_tokens"] + usage["output_tokens"]

    return {
        "rollout_file": str(path),
        "rollout_sha256": sha256(path),
        "rollout_bytes": path.stat().st_size,
        "session_meta": session_meta,
        "turn_context": turn_context,
        "developer_ckrs_plugin_instruction": developer_ckrs,
        "base_skill_list_contains_ckrs": base_skill_has_ckrs,
        "usage": usage,
        "task_complete": task_complete,
        "tool_call_count": len(tool_calls),
        "tool_calls": tool_calls,
        "tool_outputs": tool_outputs,
        "ckrs_tool_evidence": ckrs_tool_evidence,
        "ckrs_routed": bool(ckrs_tool_evidence),
        "suspicious_access_heuristic": suspicious_access,
        "answer": final_message or "",
        "assistant_message_count": len(assistant_messages),
        "event_count": len(events),
        "parse_error_count": sum(1 for e in events if "parse_error" in e),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent-id", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rollout = find_rollout(args.agent_id)
    copied = out_dir / "rollout.jsonl"
    shutil.copy2(rollout, copied)
    parsed = parse_rollout(copied)
    (out_dir / "answer.txt").write_text(parsed["answer"] + "\n", encoding="utf-8")
    (out_dir / "metrics.json").write_text(
        json.dumps(parsed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    trace = {
        "agent_id": args.agent_id,
        "rollout_source": str(rollout),
        "rollout_sha256": parsed["rollout_sha256"],
        "tool_calls": parsed["tool_calls"],
        "ckrs_tool_evidence": parsed["ckrs_tool_evidence"],
        "suspicious_access_heuristic": parsed["suspicious_access_heuristic"],
    }
    (out_dir / "trace_summary.json").write_text(
        json.dumps(trace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "out_dir": str(out_dir),
                "rollout": str(rollout),
                "answer_chars": len(parsed["answer"]),
                "tool_calls": parsed["tool_call_count"],
                "ckrs_routed": parsed["ckrs_routed"],
                "usage": parsed["usage"],
                "duration_ms": (parsed["task_complete"] or {}).get("duration_ms"),
                "suspicious": len(parsed["suspicious_access_heuristic"]),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
