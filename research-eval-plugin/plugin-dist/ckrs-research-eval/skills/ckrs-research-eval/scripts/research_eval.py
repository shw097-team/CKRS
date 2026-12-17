#!/usr/bin/env python3
"""CKRS Research Eval — small, deterministic, standard-library CLI.

This is an additive evaluation tool. It does not import CKRS or PA-ASES runtime
modules and never executes retrieved source text.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1
MAX_JSON_BYTES = 16 * 1024 * 1024
DIGEST_FIELDS = {
    "CKRSResearchEvalBaseline": "baseline_digest",
    "CKRSResearchEvalUpgradeTarget": "target_digest",
    "CKRSResearchEvalScore": "evaluation_digest",
    "CKRSResearchEvalComparison": "comparison_digest",
}
VALID_MODES = {"formal", "fixture"}
VALID_STATUS = {"completed", "partial", "blocked", "failed"}
VALID_VERDICTS = {"UPGRADE_EFFECTIVE", "NO_IMPROVEMENT", "REGRESSION",
                  "HOLD_INCOMPLETE", "HOLD_TAMPERED"}
DEFAULT_THRESHOLDS = {
    "min_tasks": 48,
    "min_repeats": 2,
    "required_strata": ["S1", "S2", "S3", "S4"],
    "required_arms": ["native", "current", "upgrade"],
    "required_improvements": ["breadth", "depth", "overall_coverage", "usability"],
    "min_gain": {
        "breadth": 0.05,
        "depth": 0.05,
        "overall_coverage": 0.05,
        "usability": 0.05,
    },
    "max_cost_ratio": 3.0,
    "min_traceability": 0.90,
    "correctness_noninferiority_margin": -0.02,
    "critical_errors_zero": True,
}


class CliError(RuntimeError):
    def __init__(self, code: str, message: str, exit_code: int = 2):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.exit_code = exit_code


def utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def digest_obj(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_hex64(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(
        c in "0123456789abcdef" for c in value)


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number: {value}")


def read_json(path: Path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise CliError("SOURCE_MISSING", f"JSON input missing: {path}", 2)
    if path.stat().st_size > MAX_JSON_BYTES:
        raise CliError("SOURCE_TOO_LARGE", f"JSON exceeds {MAX_JSON_BYTES} bytes", 2)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"),
                          parse_constant=_reject_constant)
    except Exception as exc:  # noqa: BLE001
        raise CliError("JSON_INVALID", f"{path}: {exc}", 2) from exc
    if not isinstance(data, dict):
        raise CliError("SCHEMA_INVALID", "top-level JSON must be an object", 2)
    return data


def write_json(path: Path, obj: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    target = path.resolve()
    tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2,
                              allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    return target


def num(value: Any, field: str, *, positive: bool = False,
        nonnegative: bool = True, maximum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CliError("SCHEMA_INVALID", f"{field} must be a finite number", 2)
    value = float(value)
    if not math.isfinite(value):
        raise CliError("SCHEMA_INVALID", f"{field} must be finite", 2)
    if positive and value <= 0:
        raise CliError("SCHEMA_INVALID", f"{field} must be > 0", 2)
    if nonnegative and value < 0:
        raise CliError("SCHEMA_INVALID", f"{field} must be >= 0", 2)
    if maximum is not None and value > maximum:
        raise CliError("SCHEMA_INVALID", f"{field} must be <= {maximum}", 2)
    return value


def finite_or_none(value: Any, field: str) -> float | None:
    if value is None:
        return None
    return num(value, field)


def bool_strict(value: Any, field: str, *,
                required: bool = False, default: bool | None = None) -> bool | None:
    if value is None:
        if required:
            raise CliError("SCHEMA_INVALID", f"{field} must be JSON boolean", 2)
        return default
    if type(value) is not bool:
        raise CliError("SCHEMA_INVALID", f"{field} must be JSON boolean", 2)
    return value


def _path_has_reparse(path: Path) -> bool:
    cur = Path(os.path.abspath(path))
    while True:
        try:
            st = os.lstat(cur)
            if getattr(st, "st_file_attributes", 0) & 0x400:
                return True
            if cur.is_symlink():
                return True
        except FileNotFoundError:
            break
        if cur.parent == cur:
            break
        cur = cur.parent
    return False


def confined_source(base_dir: Path, rel_path: str) -> Path:
    if not isinstance(rel_path, str) or not rel_path.strip():
        raise CliError("PATH_INVALID", "evidence source path missing", 2)
    p = Path(rel_path)
    if p.is_absolute() or ".." in p.parts:
        raise CliError("PATH_ESCAPE", f"source path must stay under input directory: {rel_path}", 3)
    root = base_dir.resolve()
    candidate = Path(os.path.abspath(root / p))
    if _path_has_reparse(candidate):
        raise CliError("PATH_REPARSE", f"source path uses reparse/symlink: {rel_path}", 3)
    target = candidate.resolve()
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise CliError("PATH_ESCAPE", f"source path escaped: {rel_path}", 3) from exc
    if _path_has_reparse(target):
        raise CliError("PATH_REPARSE", f"source path uses reparse/symlink: {rel_path}", 3)
    if not target.is_file():
        raise CliError("SOURCE_MISSING", f"evidence missing: {rel_path}", 2)
    return target


def validate_bundle(bundle: dict, base_dir: Path | None = None) -> dict:
    if bundle.get("schema_version") != 1 or bundle.get("kind") != "CKRSResearchEvalBundle":
        raise CliError("SCHEMA_INVALID", "ResultBundle schema_version/kind invalid", 2)
    if not isinstance(bundle.get("mission_id"), str) or not bundle["mission_id"].strip():
        raise CliError("SCHEMA_INVALID", "mission_id required", 2)
    prov = bundle.get("provenance")
    if not isinstance(prov, dict) or prov.get("mode") not in VALID_MODES:
        raise CliError("SCHEMA_INVALID", "provenance.mode must be formal or fixture", 2)
    mode = prov["mode"]
    raw_refs = prov.get("raw_refs")
    if not isinstance(raw_refs, list):
        raise CliError("SCHEMA_INVALID", "provenance.raw_refs must be a list", 2)
    if mode == "formal":
        if not str(prov.get("captured_at") or "").strip():
            raise CliError("SCHEMA_INVALID", "formal bundle requires provenance.captured_at", 2)
        if not raw_refs:
            raise CliError("EVIDENCE_MISSING", "formal bundle requires raw_refs", 2)
    raw_hashes: set[str] = set()
    for i, ref in enumerate(raw_refs):
        if not isinstance(ref, dict) or not is_hex64(ref.get("sha256")):
            raise CliError("SCHEMA_INVALID", f"raw_refs[{i}] requires sha256", 2)
        declared = ref["sha256"]
        if mode == "formal":
            ident = str(ref.get("id") or ref.get("ref") or "")
            rel = str(ref.get("path") or "")
            if not ident or not rel:
                raise CliError("SCHEMA_INVALID",
                               f"formal raw_refs[{i}] requires id and relative path", 2)
            if base_dir is None:
                raise CliError("EVIDENCE_MISSING",
                               "formal raw_refs require the bundle directory for hash recheck", 2)
            target = confined_source(base_dir, rel)
            actual = sha256_file(target)
            if actual != declared:
                raise CliError("DIGEST_MISMATCH",
                               f"formal raw_refs[{i}] sha256 mismatch: {actual} != {declared}", 3)
        else:
            if not str(ref.get("ref") or ref.get("id") or ref.get("path") or "").strip():
                raise CliError("SCHEMA_INVALID", f"raw_refs[{i}] needs ref", 2)
        raw_hashes.add(declared)

    tasks_raw = bundle.get("tasks")
    arms_raw = bundle.get("arms")
    runs_raw = bundle.get("runs")
    if not isinstance(tasks_raw, list) or not tasks_raw:
        raise CliError("SCHEMA_INVALID", "tasks must be a non-empty array", 2)
    if not isinstance(arms_raw, list) or not arms_raw:
        raise CliError("SCHEMA_INVALID", "arms must be a non-empty array", 2)
    if not isinstance(runs_raw, list) or not runs_raw:
        raise CliError("SCHEMA_INVALID", "runs must be a non-empty array", 2)

    tasks: dict[str, dict] = {}
    strata: set[str] = set()
    for i, t in enumerate(tasks_raw):
        if not isinstance(t, dict):
            raise CliError("SCHEMA_INVALID", f"tasks[{i}] not object", 2)
        tid = str(t.get("task_id") or "")
        if not tid or tid in tasks:
            raise CliError("SCHEMA_INVALID", f"task_id missing/duplicate: {tid!r}", 2)
        stratum = str(t.get("stratum") or "")
        if not stratum:
            raise CliError("SCHEMA_INVALID", f"{tid} stratum missing", 2)
        strata.add(stratum)
        weight = num(t.get("weight", 1), f"tasks[{tid}].weight", positive=True)
        repeats = t.get("repeats", 1)
        if isinstance(repeats, bool) or not isinstance(repeats, int) or repeats < 1:
            raise CliError("SCHEMA_INVALID", f"{tid}.repeats must be int >= 1", 2)
        points = t.get("gold_points")
        if not isinstance(points, list) or not points:
            raise CliError("SCHEMA_INVALID", f"{tid}.gold_points must be non-empty", 2)
        pts: dict[str, dict] = {}
        for j, p in enumerate(points):
            if not isinstance(p, dict) or not str(p.get("id") or ""):
                raise CliError("SCHEMA_INVALID", f"{tid}.gold_points[{j}] needs id", 2)
            pid = str(p["id"])
            if pid in pts:
                raise CliError("SCHEMA_INVALID", f"{tid} duplicate gold point {pid}", 2)
            pw = num(p.get("weight", 1), f"{tid}.{pid}.weight", positive=True)
            material = bool_strict(p.get("material"), f"{tid}.{pid}.material",
                                   required=False, default=True)
            pts[pid] = {"id": pid, "weight": pw, "material": bool(material)}
        tasks[tid] = {"task_id": tid, "stratum": stratum, "weight": weight,
                      "repeats": repeats, "points": pts}

    arms: dict[str, dict] = {}
    roles: set[str] = set()
    for i, a in enumerate(arms_raw):
        if not isinstance(a, dict):
            raise CliError("SCHEMA_INVALID", f"arms[{i}] not object", 2)
        aid = str(a.get("arm_id") or "")
        if not aid or aid in arms:
            raise CliError("SCHEMA_INVALID", f"arm_id missing/duplicate: {aid!r}", 2)
        role = str(a.get("role") or "")
        if role not in {"native", "current", "upgrade", "reference"}:
            raise CliError("SCHEMA_INVALID", f"arm {aid} role invalid", 2)
        if role in roles and role != "reference":
            raise CliError("SCHEMA_INVALID", f"duplicate active role {role}", 2)
        if role != "reference":
            roles.add(role)
        opt_in = bool_strict(a.get("opt_in"), f"arm {aid}.opt_in",
                             required=False, default=False)
        ext_auth = a.get("extension_authorization")
        if ext_auth is not None and not isinstance(ext_auth, str):
            raise CliError("SCHEMA_INVALID",
                           f"arm {aid}.extension_authorization must be string", 2)
        arms[aid] = {
            "arm_id": aid, "role": role,
            "version": str(a.get("version") or ""),
            "toolchain": a.get("toolchain") if isinstance(a.get("toolchain"), list) else [],
            "budget_mode": str(a.get("budget_mode") or "standard"),
            "opt_in": bool(opt_in),
            "extension_authorization": str(ext_auth or ""),
        }
    if not {"native", "current", "upgrade"}.issubset(roles):
        raise CliError("SCHEMA_INVALID", "bundle requires native, current and upgrade arms", 2)

    runs: dict[tuple[str, str, int], dict] = {}
    run_ids: set[str] = set()
    for i, r in enumerate(runs_raw):
        if not isinstance(r, dict):
            raise CliError("SCHEMA_INVALID", f"runs[{i}] not object", 2)
        rid = str(r.get("run_id") or "")
        if not rid or rid in run_ids:
            raise CliError("SCHEMA_INVALID", f"run_id missing/duplicate: {rid!r}", 2)
        run_ids.add(rid)
        tid, aid = str(r.get("task_id") or ""), str(r.get("arm_id") or "")
        if tid not in tasks or aid not in arms:
            raise CliError("SCHEMA_INVALID", f"run {rid} references unknown task/arm", 2)
        rep = r.get("repeat", 1)
        if isinstance(rep, bool) or not isinstance(rep, int) or rep < 1 or rep > tasks[tid]["repeats"]:
            raise CliError("SCHEMA_INVALID", f"run {rid} repeat invalid", 2)
        key = (tid, aid, rep)
        if key in runs:
            raise CliError("SCHEMA_INVALID", f"duplicate arm/task/repeat: {key}", 2)
        status = str(r.get("status") or "")
        if status not in VALID_STATUS:
            raise CliError("SCHEMA_INVALID", f"run {rid} status invalid", 2)
        ev = r.get("evidence")
        if not isinstance(ev, dict):
            raise CliError("SCHEMA_INVALID", f"run {rid} evidence object missing", 2)
        self_reported = bool_strict(ev.get("self_reported"),
                                    f"run {rid}.evidence.self_reported",
                                    required=True)
        if self_reported is True:
            raise CliError("SELF_REPORT_ONLY", f"run {rid} cannot use self-reported formal evidence", 3)
        if "critical_errors" not in ev:
            raise CliError("SCHEMA_INVALID", f"run {rid} evidence.critical_errors missing", 2)
        ce = ev.get("critical_errors")
        if isinstance(ce, bool) or not isinstance(ce, int) or ce < 0:
            raise CliError("SCHEMA_INVALID", f"run {rid} critical_errors invalid", 2)

        claims = r.get("claims")
        coverage = r.get("coverage")
        usability = r.get("usability")
        cost = r.get("cost")
        if not isinstance(claims, list) or not isinstance(coverage, list):
            raise CliError("SCHEMA_INVALID", f"run {rid} claims/coverage must be arrays", 2)
        if not isinstance(usability, dict) or not isinstance(cost, dict):
            raise CliError("SCHEMA_INVALID", f"run {rid} usability/cost must be objects", 2)
        claim_ids: set[str] = set()
        norm_claims = []
        for j, c in enumerate(claims):
            if not isinstance(c, dict) or not str(c.get("claim_id") or ""):
                raise CliError("SCHEMA_INVALID", f"run {rid} claim[{j}] needs claim_id", 2)
            cid = str(c["claim_id"])
            if cid in claim_ids:
                raise CliError("SCHEMA_INVALID", f"run {rid} duplicate claim {cid}", 2)
            claim_ids.add(cid)
            pid = str(c.get("point_id") or "")
            if pid not in tasks[tid]["points"]:
                raise CliError("SCHEMA_INVALID", f"run {rid} claim {cid} unknown point_id {pid}", 2)
            verdict = str(c.get("verdict") or "")
            if verdict not in {"correct", "incorrect", "unsupported", "overstated"}:
                raise CliError("SCHEMA_INVALID", f"run {rid} claim {cid} verdict invalid", 2)
            locator = str(c.get("locator") or "").strip()
            snap = str(c.get("source_snapshot_sha256") or "")
            if snap and not is_hex64(snap):
                raise CliError("SCHEMA_INVALID",
                               f"run {rid} claim {cid} source_snapshot_sha256 invalid", 2)
            material = bool_strict(c.get("material"), f"run {rid} claim {cid}.material",
                                   required=False, default=True)
            norm_claims.append({
                "claim_id": cid, "point_id": pid,
                "material": bool(material),
                "verdict": verdict, "locator": locator,
                "snapshot": snap,
            })
        norm_cov = []
        for j, c in enumerate(coverage):
            if not isinstance(c, dict):
                raise CliError("SCHEMA_INVALID", f"run {rid} coverage[{j}] not object", 2)
            gid = str(c.get("gold_id") or "")
            if gid not in tasks[tid]["points"]:
                raise CliError("SCHEMA_INVALID", f"run {rid} coverage unknown gold_id {gid}", 2)
            hit = bool_strict(c.get("hit"), f"run {rid} coverage[{j}].hit", required=True)
            depth = num(c.get("depth", 0), f"run {rid} coverage depth")
            norm_cov.append({"gold_id": gid, "hit": bool(hit),
                             "depth": depth})
        score = num(usability.get("score"), f"run {rid} usability.score")
        maximum = num(usability.get("max"), f"run {rid} usability.max", positive=True)
        if score > maximum:
            raise CliError("SCHEMA_INVALID", f"run {rid} usability.score > max", 2)
        cost_fields = ("wall_seconds", "tokens", "usd", "searches", "opens")
        missing_cost = [f for f in cost_fields if f not in cost]
        if missing_cost:
            raise CliError("SCHEMA_INVALID",
                           f"run {rid} cost missing fields: {missing_cost}", 2)
        norm_cost = {
            f: num(cost[f], f"run {rid} cost.{f}")
            for f in cost_fields
        }
        if mode == "formal" and max(norm_cost["usd"], norm_cost["tokens"],
                                    norm_cost["wall_seconds"]) <= 0:
            raise CliError("SCHEMA_INVALID",
                           f"run {rid} formal cost must have one positive metered field", 2)
        runs[key] = {
            "run_id": rid, "task_id": tid, "arm_id": aid, "repeat": rep,
            "status": status, "claims": norm_claims, "coverage": norm_cov,
            "usability": score / maximum, "cost": norm_cost,
            "critical_errors": ce,
        }
    return {"mode": mode, "tasks": tasks, "arms": arms, "runs": runs,
            "strata": sorted(strata), "raw_hashes": raw_hashes}


def score_run(task: dict, run: dict, *, raw_hashes: set[str],
              mode: str) -> dict:
    pts = task["points"]
    total_w = sum(p["weight"] for p in pts.values())
    material_pts = {pid: p for pid, p in pts.items() if p["material"]}
    material_total_w = sum(p["weight"] for p in material_pts.values())
    claims = run["claims"]
    correct_by_point: dict[str, bool] = {}
    material_claims = [c for c in claims if c["material"]]
    valid_trace = 0
    for c in material_claims:
        trace_ok = bool(
            c["locator"] and c["snapshot"] and
            (c["snapshot"] in raw_hashes if mode == "formal"
             else is_hex64(c["snapshot"])))
        if trace_ok:
            valid_trace += 1
        if c["verdict"] == "correct" and trace_ok:
            correct_by_point[c["point_id"]] = True
    correct_w = sum(p["weight"] for pid, p in material_pts.items()
                    if correct_by_point.get(pid, False))
    correctness = correct_w / material_total_w if material_total_w else 0.0
    traceability = (valid_trace / len(material_claims)) if material_claims else 0.0

    cov_hit = {}
    for item in run["coverage"]:
        if item["hit"]:
            old = cov_hit.get(item["gold_id"], -1.0)
            cov_hit[item["gold_id"]] = max(old, item["depth"])
    breadth_w = sum(p["weight"] for pid, p in pts.items() if pid in cov_hit)
    depth_w = sum(p["weight"] * min(cov_hit[pid], 3.0) / 3.0
                  for pid, p in pts.items() if pid in cov_hit)
    breadth = breadth_w / total_w if total_w else 0.0
    depth = depth_w / total_w if total_w else 0.0
    overall = math.sqrt(max(0.0, breadth * depth))
    return {
        "correctness": correctness,
        "critical_errors": float(run["critical_errors"]),
        "traceability": traceability,
        "breadth": breadth,
        "depth": depth,
        "overall_coverage": overall,
        "usability": run["usability"],
        "cost": run["cost"],
        "claims_count": len(claims),
        "material_claims_count": len(material_claims),
    }


METRICS = ("correctness", "critical_errors", "traceability", "breadth",
           "depth", "overall_coverage", "usability")


def score_bundle(bundle: dict, base_dir: Path | None = None) -> dict:
    info = validate_bundle(bundle, base_dir=base_dir)
    tasks, arms, runs = info["tasks"], info["arms"], info["runs"]
    per_run: list[dict] = []
    by_arm_task: dict[str, dict[str, list[dict]]] = {a: {} for a in arms}
    missing = []
    for tid, task in tasks.items():
        for aid in arms:
            for rep in range(1, task["repeats"] + 1):
                run = runs.get((tid, aid, rep))
                if run is None or run["status"] != "completed":
                    missing.append({"task_id": tid, "arm_id": aid, "repeat": rep,
                                    "status": None if run is None else run["status"]})
                    continue
                row = score_run(task, run, raw_hashes=info["raw_hashes"],
                                mode=info["mode"])
                row.update({"run_id": run["run_id"], "task_id": tid,
                            "arm_id": aid, "repeat": rep})
                per_run.append(row)
                by_arm_task[aid].setdefault(tid, []).append(row)

    arm_out: dict[str, dict] = {}
    # per-task raw cost means by arm
    task_cost_raw: dict[str, dict[str, dict]] = {a: {} for a in arms}
    for aid in arms:
        for tid in tasks:
            rows = by_arm_task[aid].get(tid, [])
            if not rows:
                continue
            task_cost_raw[aid][tid] = {
                f: sum(r["cost"][f] for r in rows) / len(rows)
                for f in ("wall_seconds", "tokens", "usd", "searches", "opens")
            }
    for aid in arms:
        metrics = {}
        for metric in METRICS:
            weighted_sum = 0.0
            weight_total = 0.0
            for tid, task in tasks.items():
                rows = by_arm_task[aid].get(tid, [])
                if not rows:
                    continue
                val = sum(r[metric] for r in rows) / len(rows)
                weighted_sum += val * task["weight"]
                weight_total += task["weight"]
            metrics[metric] = (weighted_sum / weight_total) if weight_total else None
        metrics["critical_errors"] = float(
            sum(r["critical_errors"] for r in per_run if r["arm_id"] == aid))
        costs = {}
        for field in ("wall_seconds", "tokens", "usd", "searches", "opens"):
            vals = [r["cost"][field] for r in per_run if r["arm_id"] == aid]
            costs[field] = (sum(vals) / len(vals)) if vals else None
        observed_repeats = min(
            (len(by_arm_task[aid].get(tid, [])) for tid in tasks), default=0)
        arm_out[aid] = {
            "role": arms[aid]["role"], "version": arms[aid]["version"],
            "budget_mode": arms[aid]["budget_mode"],
            "toolchain": list(arms[aid]["toolchain"]),
            "opt_in": bool(arms[aid]["opt_in"]),
            "extension_authorization": arms[aid]["extension_authorization"],
            "metrics": metrics, "mean_cost": costs,
            "observed_min_repeats": observed_repeats,
            "completed_runs": sum(1 for r in per_run if r["arm_id"] == aid),
        }
    # primary cost: first field positive for every arm/task cell; otherwise
    # the score is incomplete and compare cannot pass.
    native_cost = next((arm_out[a]["mean_cost"] for a in arms
                        if arm_out[a]["role"] == "native"), {})
    cost_field = None
    for candidate_field in ("usd", "tokens", "wall_seconds"):
        if all(task_cost_raw.get(a, {}).get(tid, {}).get(candidate_field, 0) > 0
               for a in arms for tid in tasks):
            cost_field = candidate_field
            break
    for aid in arm_out:
        c = arm_out[aid]["mean_cost"].get(cost_field) if cost_field else None
        n = native_cost.get(cost_field) if cost_field else None
        arm_out[aid]["primary_cost_field"] = cost_field
        arm_out[aid]["cost_ratio_native"] = (c / n) if c is not None and n else None
        ratios_by_task = {}
        native_arm = next((a for a in arms if arm_out[a]["role"] == "native"), None)
        if cost_field and native_arm and native_arm in task_cost_raw:
            for tid in tasks:
                c_arm = task_cost_raw[aid].get(tid, {}).get(cost_field)
                n_arm = task_cost_raw[native_arm].get(tid, {}).get(cost_field)
                if c_arm is None or not n_arm or n_arm <= 0:
                    continue
                ratios_by_task[tid] = c_arm / n_arm
        vals = sorted(ratios_by_task.values())

        def pct(q: float) -> float | None:
            if not vals:
                return None
            idx = (len(vals) - 1) * q
            lo, hi = int(math.floor(idx)), int(math.ceil(idx))
            if lo == hi:
                return vals[lo]
            return vals[lo] + (vals[hi] - vals[lo]) * (idx - lo)

        arm_out[aid]["cost_ratio_by_task"] = ratios_by_task
        arm_out[aid]["cost_ratio_mean"] = (sum(vals) / len(vals)) if vals else arm_out[aid]["cost_ratio_native"]
        arm_out[aid]["cost_ratio_p90"] = pct(0.90)
        arm_out[aid]["cost_ratio_max"] = max(vals) if vals else arm_out[aid]["cost_ratio_native"]

    eval_obj = {
        "schema_version": 1,
        "kind": "CKRSResearchEvalScore",
        "mission_id": bundle["mission_id"],
        "created_at": str((bundle.get("provenance") or {}).get("captured_at") or "UNDATED"),
        "provenance_mode": info["mode"],
        "evidence_class": "FORMAL_CANDIDATE" if info["mode"] == "formal" else "TEST_ENV_ONLY",
        "task_count": len(tasks),
        "arm_count": len(arms),
        "strata": info["strata"],
        "task_repeats": sorted({t["repeats"] for t in tasks.values()}),
        "observed_min_repeats": min(
            (a["observed_min_repeats"] for a in arm_out.values()), default=0),
        "complete": (not missing) and cost_field is not None,
        "cost_ratio_complete": cost_field is not None,
        "missing_runs": missing[:200],
        "arms": arm_out,
        "limitations": [
            "This score is computed only from supplied typed evidence records.",
            "Formal claims still require independent acceptance outside this tool.",
        ],
    }
    eval_obj["evaluation_digest"] = digest_obj(
        {k: v for k, v in eval_obj.items() if k != "evaluation_digest"})
    return eval_obj


def _merge_thresholds(raw: dict | None) -> dict:
    merged = json.loads(json.dumps(DEFAULT_THRESHOLDS))
    if raw is None:
        return merged
    if not isinstance(raw, dict):
        raise CliError("SCHEMA_INVALID", "thresholds must be an object", 2)
    for k, v in raw.items():
        if k == "min_gain":
            if not isinstance(v, dict):
                raise CliError("SCHEMA_INVALID", "thresholds.min_gain must be object", 2)
            merged["min_gain"].update(v)
        else:
            merged[k] = v
    return merged


def make_baseline(input_path: Path, out_dir: Path) -> tuple[dict, dict]:
    raw = read_json(input_path)
    if raw.get("schema_version") != 1 or raw.get("kind") != "CKRSResearchEvalBaselineInput":
        raise CliError("SCHEMA_INVALID", "BaselineInput kind/schema invalid", 2)
    if not str(raw.get("mission_id") or "").strip():
        raise CliError("SCHEMA_INVALID", "mission_id required", 2)
    if not str(raw.get("captured_at") or "").strip():
        raise CliError("SCHEMA_INVALID", "captured_at required for deterministic target", 2)
    base_dir = input_path.parent.resolve()
    sources = raw.get("sources")
    if not isinstance(sources, list) or not sources:
        raise CliError("EVIDENCE_MISSING", "At least one frozen evidence source required", 2)
    checked_sources = []
    source_ids = set()
    out_root = out_dir.resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    for i, src in enumerate(sources):
        if not isinstance(src, dict):
            raise CliError("SCHEMA_INVALID", f"sources[{i}] invalid", 2)
        sid = str(src.get("id") or "")
        if not sid or sid in source_ids:
            raise CliError("SCHEMA_INVALID", f"source id missing/duplicate: {sid!r}", 2)
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", sid) or sid in {".", ".."}:
            raise CliError("SCHEMA_INVALID", f"source id unsafe: {sid!r}", 2)
        source_ids.add(sid)
        declared = src.get("sha256")
        if not is_hex64(declared):
            raise CliError("SCHEMA_INVALID", f"source {sid} sha256 invalid", 2)
        target = confined_source(base_dir, str(src.get("path") or ""))
        actual = sha256_file(target)
        if actual != declared:
            raise CliError("DIGEST_MISMATCH",
                           f"source {sid} sha256 mismatch: {actual} != {declared}", 3)
        try:
            dest_rel = target.relative_to(out_root)
            dest = target
        except ValueError:
            dest_rel = Path("evidence") / sid / target.name
            dest = out_root / dest_rel
            try:
                dest.resolve().relative_to(out_root)
            except ValueError as exc:
                raise CliError("PATH_ESCAPE", "baseline copy escaped output dir", 3) from exc
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.resolve() != target:
                shutil.copyfile(target, dest)
        checked_sources.append({
            "id": sid, "path": dest_rel.as_posix(),
            "sha256": actual, "bytes": dest.stat().st_size,
            "benchmark": str(src.get("benchmark") or ""),
            "role": str(src.get("role") or "evidence"),
        })
    arms_raw = raw.get("arms")
    if not isinstance(arms_raw, list) or not arms_raw:
        raise CliError("SCHEMA_INVALID", "arms required", 2)
    arms = {}
    roles = set()
    for a in arms_raw:
        if not isinstance(a, dict) or not str(a.get("arm_id") or ""):
            raise CliError("SCHEMA_INVALID", "baseline arm missing arm_id", 2)
        aid = str(a["arm_id"])
        if aid in arms:
            raise CliError("SCHEMA_INVALID", f"duplicate arm {aid}", 2)
        role = str(a.get("role") or "")
        if role not in {"native", "current", "reference"}:
            raise CliError("SCHEMA_INVALID", f"baseline arm role invalid for {aid}", 2)
        roles.add(role)
        arms[aid] = {
            "arm_id": aid, "role": role,
            "version": str(a.get("version") or ""),
            "toolchain": a.get("toolchain") if isinstance(a.get("toolchain"), list) else [],
            "budget_mode": str(a.get("budget_mode") or "standard"),
        }
    if not {"native", "current"}.issubset(roles):
        raise CliError("SCHEMA_INVALID", "baseline requires native and current arms", 2)
    obs_raw = raw.get("observations")
    if not isinstance(obs_raw, list) or not obs_raw:
        raise CliError("SCHEMA_INVALID", "observations required", 2)
    observations = []
    metrics_by_arm: dict[str, dict[str, float]] = {aid: {} for aid in arms}
    for i, o in enumerate(obs_raw):
        if not isinstance(o, dict):
            raise CliError("SCHEMA_INVALID", f"observations[{i}] invalid", 2)
        aid, sid, metric = str(o.get("arm_id") or ""), str(o.get("source_id") or ""), str(o.get("metric") or "")
        if aid not in arms or sid not in source_ids or not metric:
            raise CliError("SCHEMA_INVALID", f"observation {i} references unknown arm/source/metric", 2)
        value = num(o.get("value"), f"observations[{i}].value")
        maximum = num(o.get("max"), f"observations[{i}].max", positive=True)
        if value > maximum:
            raise CliError("SCHEMA_INVALID", f"observation {i} value > max", 2)
        norm = value / maximum
        observations.append({
            "arm_id": aid, "source_id": sid, "metric": metric,
            "value": value, "max": maximum, "normalized": norm,
            "note": str(o.get("note") or ""),
        })
        # Multiple observations of same metric are averaged by arm.
        metrics_by_arm[aid].setdefault(metric, 0.0)
        metrics_by_arm[aid][metric] += norm
        metrics_by_arm[aid].setdefault(f"count::{metric}", 0)
        metrics_by_arm[aid][f"count::{metric}"] += 1
    for aid, vals in metrics_by_arm.items():
        for key in list(vals):
            if key.startswith("count::"):
                metric = key.split("::", 1)[1]
                vals[metric] = vals[metric] / vals[key]
                del vals[key]
    cost_raw = raw.get("cost_observations") or []
    if not isinstance(cost_raw, list):
        raise CliError("SCHEMA_INVALID", "cost_observations must be array", 2)
    cost_by_arm: dict[str, dict[str, float]] = {aid: {} for aid in arms}
    cost_observations = []
    for i, c in enumerate(cost_raw):
        if not isinstance(c, dict):
            raise CliError("SCHEMA_INVALID", f"cost_observations[{i}] invalid", 2)
        aid, sid, metric = str(c.get("arm_id") or ""), str(c.get("source_id") or ""), str(c.get("metric") or "")
        if aid not in arms or sid not in source_ids or not metric:
            raise CliError("SCHEMA_INVALID", f"cost observation {i} references unknown arm/source/metric", 2)
        value = num(c.get("value"), f"cost_observations[{i}].value")
        ratio = finite_or_none(c.get("ratio_to_native"), f"cost_observations[{i}].ratio_to_native")
        entry = {"arm_id": aid, "source_id": sid, "metric": metric,
                 "value": value, "unit": str(c.get("unit") or ""),
                 "ratio_to_native": ratio, "note": str(c.get("note") or "")}
        cost_observations.append(entry)
        cost_by_arm[aid][metric] = value
        if ratio is not None:
            cost_by_arm[aid][f"{metric}_ratio_to_native"] = ratio

    thresholds = _merge_thresholds(raw.get("thresholds"))
    # validate threshold types
    min_tasks = thresholds["min_tasks"]
    min_repeats = thresholds["min_repeats"]
    if isinstance(min_tasks, bool) or not isinstance(min_tasks, int) or min_tasks < 1:
        raise CliError("SCHEMA_INVALID", "thresholds.min_tasks invalid", 2)
    if isinstance(min_repeats, bool) or not isinstance(min_repeats, int) or min_repeats < 1:
        raise CliError("SCHEMA_INVALID", "thresholds.min_repeats invalid", 2)
    num(thresholds["max_cost_ratio"], "thresholds.max_cost_ratio", positive=True)
    num(thresholds["min_traceability"], "thresholds.min_traceability", nonnegative=False)
    num(thresholds["correctness_noninferiority_margin"],
        "thresholds.correctness_noninferiority_margin", nonnegative=False)
    if not isinstance(thresholds["required_strata"], list) or not thresholds["required_strata"]:
        raise CliError("SCHEMA_INVALID", "thresholds.required_strata invalid", 2)
    if not isinstance(thresholds["required_improvements"], list):
        raise CliError("SCHEMA_INVALID", "thresholds.required_improvements invalid", 2)
    for k, v in thresholds["min_gain"].items():
        num(v, f"thresholds.min_gain.{k}", nonnegative=True)

    track_policy = raw.get("track_policy") if isinstance(raw.get("track_policy"), dict) else {
        "standard_efficiency": {
            "enabled": True, "default": True, "max_cost_ratio": 1.0,
        },
        "high_allowance": {
            "enabled": True, "requires_opt_in": True,
            "soft_ratio": 2.0, "target_ratio": 2.5, "hard_ratio": 3.0,
            "ratio_rule": "mean<=hard and p90<=hard and max<=hard",
        },
        "cross_track_claim_forbidden": True,
    }

    def by_role(role: str) -> dict | None:
        aid = next((k for k, v in arms.items() if v["role"] == role), None)
        if aid is None:
            return None
        return {"arm_id": aid, **{k: v for k, v in arms[aid].items() if k != "arm_id"},
                "metrics": metrics_by_arm.get(aid, {}),
                "cost": cost_by_arm.get(aid, {})}

    native_ref, current_ref, old_ref = by_role("native"), by_role("current"), by_role("reference")
    deficits = []
    for metric in sorted(set(metrics_by_arm.get((native_ref or {}).get("arm_id", ""), {}))
                         & set(metrics_by_arm.get((current_ref or {}).get("arm_id", ""), {}))):
        cur = metrics_by_arm[current_ref["arm_id"]][metric]
        nat = metrics_by_arm[native_ref["arm_id"]][metric]
        deficits.append({
            "metric": metric, "native": nat, "current": cur,
            "gap_current_minus_native": cur - nat,
            "deficit": cur < nat,
        })

    baseline = {
        "schema_version": 1,
        "kind": "CKRSResearchEvalBaseline",
        "mission_id": raw["mission_id"],
        "captured_at": str(raw.get("captured_at") or utc_now()),
        "evidence_level": str(raw.get("evidence_level") or "TEST_ENV_ONLY_LEGACY_BASELINE"),
        "task_suite": raw.get("task_suite") if isinstance(raw.get("task_suite"), dict) else {},
        "sources": checked_sources,
        "arms": list(arms.values()),
        "observations": observations,
        "cost_observations": cost_observations,
        "metrics_by_arm": metrics_by_arm,
        "cost_by_arm": cost_by_arm,
        "track_policy": track_policy,
        "known_strengths": raw.get("known_strengths") or [],
        "known_deficits": raw.get("known_deficits") or [],
        "limitations": raw.get("limitations") or [],
    }
    baseline["baseline_digest"] = digest_obj(baseline)
    target = {
        "schema_version": 1,
        "kind": "CKRSResearchEvalUpgradeTarget",
        "mission_id": raw["mission_id"],
        "created_at": baseline["captured_at"],
        "baseline_digest": baseline["baseline_digest"],
        "evidence_level": baseline["evidence_level"],
        "claim_scope": ("ITERATION_TARGET_LIMITED_BASELINE"
                        if baseline["evidence_level"] != "FORMAL"
                        else "ITERATION_TARGET"),
        "task_suite": baseline["task_suite"],
        "criteria": thresholds,
        "track_policy": track_policy,
        "baseline_metrics": metrics_by_arm,
        "baseline_cost": cost_by_arm,
        "native": native_ref,
        "current": current_ref,
        "reference": old_ref,
        "deficits": deficits,
        "required_matrix": {
            "min_tasks": thresholds["min_tasks"],
            "min_repeats": thresholds["min_repeats"],
            "required_strata": thresholds["required_strata"],
            "required_arms": thresholds["required_arms"],
        },
        "baseline_sources": [s["id"] for s in checked_sources],
        "known_strengths": baseline["known_strengths"],
        "known_deficits": baseline["known_deficits"],
        "limitations": baseline["limitations"],
        "required_next_evidence": [
            "Full typed 48-task/4-stratum candidate bundle before any production claim.",
            "Host telemetry plus source snapshots and locators for material claims.",
            "Independent fresh review; tool output is TEST_ENV_ONLY until accepted.",
        ],
    }
    target["target_digest"] = digest_obj(target)
    write_json(out_dir / "baseline.json", baseline)
    write_json(out_dir / "upgrade_target.json", target)
    return baseline, target


def verify_self_digest(doc: dict, expected_kind: str | None = None) -> str:
    kind = doc.get("kind")
    if expected_kind is not None and kind != expected_kind:
        raise CliError("SCHEMA_INVALID", f"expected kind {expected_kind}, got {kind}", 2)
    field = DIGEST_FIELDS.get(str(kind))
    if not field:
        raise CliError("SCHEMA_INVALID", f"unsupported self-digest kind {kind}", 2)
    declared = doc.get(field)
    if not is_hex64(declared):
        raise CliError("DIGEST_MISSING", f"{field} missing/invalid", 3)
    actual = digest_obj({k: v for k, v in doc.items() if k != field})
    if actual != declared:
        raise CliError("DIGEST_MISMATCH",
                       f"{field} mismatch: actual={actual} declared={declared}", 3)
    return declared


def compare_target(target: dict, candidate: dict) -> dict:
    target_digest = verify_self_digest(target, "CKRSResearchEvalUpgradeTarget")
    cand_digest = verify_self_digest(candidate, "CKRSResearchEvalScore")
    if target.get("criteria") is None or not isinstance(target.get("criteria"), dict):
        raise CliError("SCHEMA_INVALID", "target.criteria missing", 2)
    criteria = target["criteria"]
    provenance_mode = candidate.get("provenance_mode")
    evidence_class = candidate.get("evidence_class") or "UNKNOWN"
    candidate_formal = (provenance_mode == "formal"
                        and evidence_class == "FORMAL_CANDIDATE")
    target_evidence_level = target.get("evidence_level") or "UNKNOWN"
    candidate_arms = candidate.get("arms") or {}
    required_arms = criteria.get("required_arms") or ["native", "current", "upgrade"]
    role_to_arm = {}
    for aid, arm in candidate_arms.items():
        if arm.get("role") in required_arms and arm.get("role") not in role_to_arm:
            role_to_arm[arm["role"]] = aid

    out = {
        "schema_version": 1,
        "kind": "CKRSResearchEvalComparison",
        "mission_id": target.get("mission_id"),
        "created_at": str(candidate.get("created_at") or target.get("created_at") or "UNDATED"),
        "target_digest": target_digest,
        "candidate_digest": cand_digest,
        "provenance_mode": provenance_mode,
        "evidence_class": evidence_class,
        "target_evidence_level": target_evidence_level,
        "test_env_only": not candidate_formal or target_evidence_level != "FORMAL",
        "claim_scope": target.get("claim_scope") or "ITERATION_TARGET",
        "verdict": "HOLD_INCOMPLETE",
        "ok": False,
        "passed": False,
        "reasons": [],
        "gates": {},
        "deltas": {},
        "remediation": [],
        "target_baseline": target.get("baseline_metrics"),
    }

    def finish(verdict: str, reason: str | None = None) -> dict:
        if verdict == "UPGRADE_EFFECTIVE" and not candidate_formal:
            out["would_be_verdict"] = "UPGRADE_EFFECTIVE"
            verdict = "HOLD_INCOMPLETE"
            out["reasons"].append(
                "TEST_ENV_ONLY_FIXTURE_CANNOT_CLAIM_UPGRADE_EFFECTIVE")
            out["remediation"].append({
                "metric": "evidence_class",
                "requirement": "REQ-RE-05/06",
                "finding": "fixture/TEST_ENV_ONLY candidate met numeric gates",
                "action": "rerun with formal host telemetry and verified raw_refs before an effective verdict",
            })
        out["verdict"] = verdict
        out["ok"] = (verdict == "UPGRADE_EFFECTIVE")
        out["passed"] = out["ok"]
        if reason:
            out["reasons"].append(reason)
        out["comparison_digest"] = digest_obj(out)
        return out

    missing_roles = [r for r in required_arms if r not in role_to_arm]
    if missing_roles:
        out["gates"]["required_arms"] = {"ok": False, "missing": missing_roles}
        out["remediation"].append({
            "metric": "comparison_completeness",
            "requirement": "REQ-RE-04",
            "finding": f"missing candidate arm roles: {missing_roles}",
            "action": "run the same frozen task suite for native, current and upgrade arms",
        })
        return finish("HOLD_INCOMPLETE")
    native = candidate_arms[role_to_arm["native"]]
    current = candidate_arms[role_to_arm["current"]]
    upgrade = candidate_arms[role_to_arm["upgrade"]]
    budget_mode = str(upgrade.get("budget_mode") or "standard")
    if budget_mode not in {"standard", "high"}:
        out["gates"]["track"] = {"ok": False, "reason": f"invalid budget_mode {budget_mode}"}
        out["remediation"].append({
            "metric": "track", "requirement": "REQ-RE-04",
            "finding": "invalid candidate budget_mode",
            "action": "use standard or opt-in high allowance track",
        })
        return finish("HOLD_INCOMPLETE")
    track_policy = target.get("track_policy") or {}
    high_policy = track_policy.get("high_allowance") or {}
    std_policy = track_policy.get("standard_efficiency") or {}
    if budget_mode == "high":
        if not high_policy.get("enabled", True):
            return finish("HOLD_INCOMPLETE", "high_allowance track disabled")
        if high_policy.get("requires_opt_in", True) and not upgrade.get("opt_in"):
            out["gates"]["track"] = {"ok": False, "reason": "high_allowance requires explicit opt_in"}
            out["remediation"].append({
                "metric": "track", "requirement": "REQ-04-H-N",
                "finding": "high_allowance run has no opt-in",
                "action": "obtain Owner/task opt-in and rerun with recorded authorization",
            })
            return finish("HOLD_INCOMPLETE")
        max_cost = float(high_policy.get("hard_ratio", criteria["max_cost_ratio"]))
        soft_ratio = float(high_policy.get("soft_ratio", 2.0))
        target_ratio = float(high_policy.get("target_ratio", 2.5))
    else:
        max_cost = float(std_policy.get("max_cost_ratio", 1.0))
        soft_ratio = max_cost
        target_ratio = max_cost
    out["track"] = budget_mode
    out["cross_track_claim_allowed"] = False

    task_count = int(candidate.get("task_count") or 0)
    min_tasks = int(criteria.get("min_tasks") or 1)
    min_repeats = int(criteria.get("min_repeats") or 1)
    required_strata = set(criteria.get("required_strata") or [])
    candidate_strata = set(candidate.get("strata") or [])
    completeness_ok = (
        bool(candidate.get("complete"))
        and task_count >= min_tasks
        and int(candidate.get("observed_min_repeats") or 0) >= min_repeats
        and required_strata.issubset(candidate_strata)
    )
    out["gates"]["completeness"] = {
        "ok": completeness_ok,
        "task_count": task_count, "min_tasks": min_tasks,
        "observed_min_repeats": int(candidate.get("observed_min_repeats") or 0),
        "min_repeats": min_repeats,
        "missing_strata": sorted(required_strata - candidate_strata),
        "complete": bool(candidate.get("complete")),
    }
    if not completeness_ok:
        out["remediation"].append({
            "metric": "comparison_completeness",
            "requirement": "REQ-RE-03/04",
            "finding": "candidate matrix is incomplete or below target size/repeat/strata requirements",
            "action": "complete all arm-task-repeat cells including every required stratum",
        })
        return finish("HOLD_INCOMPLETE")

    def metric(arm: dict, name: str) -> float:
        m = (arm.get("metrics") or {}).get(name)
        if m is None:
            raise CliError("SCHEMA_INVALID", f"candidate metric missing: {name}", 2)
        return float(m)

    try:
        U = {m: metric(upgrade, m) for m in METRICS}
        N = {m: metric(native, m) for m in METRICS}
        C = {m: metric(current, m) for m in METRICS}
        cost_ratio = upgrade.get("cost_ratio_mean", upgrade.get("cost_ratio_native"))
        cost_p90 = upgrade.get("cost_ratio_p90", cost_ratio)
        cost_max = upgrade.get("cost_ratio_max", cost_ratio)
        if cost_ratio is None:
            out["gates"]["cost_ratio"] = {"ok": False, "reason": "native cost baseline missing/zero"}
            out["remediation"].append({
                "metric": "cost_ratio", "requirement": "REQ-RE-04",
                "finding": "native cost reference unavailable",
                "action": "record finite host cost for native and upgrade arms",
            })
            return finish("HOLD_INCOMPLETE")
        cost_ratio = float(cost_ratio)
        cost_p90 = float(cost_p90)
        cost_max = float(cost_max)
    except (TypeError, ValueError) as exc:
        raise CliError("SCHEMA_INVALID", f"candidate metric invalid: {exc}", 2) from exc

    deltas = {m: U[m] - N[m] for m in METRICS}
    deltas_current = {m: U[m] - C[m] for m in METRICS}
    out["deltas"] = {"upgrade_minus_native": deltas,
                     "upgrade_minus_current": deltas_current,
                     "cost_ratio_native": cost_ratio}
    margin = float(criteria["correctness_noninferiority_margin"])
    min_trace = float(criteria["min_traceability"])
    min_gain = criteria.get("min_gain") or {}

    correctness_ok = deltas["correctness"] >= margin
    critical_ok = (not criteria.get("critical_errors_zero", True)) or (U["critical_errors"] == 0)
    trace_ok = U["traceability"] >= min_trace
    cost_ok = cost_ratio <= max_cost and cost_p90 <= max_cost and cost_max <= max_cost
    regression = False
    if not correctness_ok:
        regression = True
        out["reasons"].append(
            f"correctness noninferiority failed: delta={deltas['correctness']:.4f} < {margin:.4f}")
        out["remediation"].append({
            "metric": "correctness", "requirement": "REQ-RE-04",
            "finding": "upgrade correctness below native noninferiority margin",
            "action": "protect verified claims, require source-grounded counterevidence and re-run",
        })
    if not critical_ok:
        regression = True
        out["reasons"].append("critical_errors > 0")
        out["remediation"].append({
            "metric": "critical_errors", "requirement": "REQ-RE-04/06",
            "finding": "critical error remains in upgrade candidate",
            "action": "block promotion; repair and rerun with fresh review",
        })
    if not trace_ok:
        regression = True
        out["reasons"].append(f"traceability {U['traceability']:.4f} < {min_trace:.4f}")
        out["remediation"].append({
            "metric": "traceability", "requirement": "REQ-RE-03/06",
            "finding": "claim-to-evidence traceability below target",
            "action": "add snapshot-hash locators and raw host evidence to material claims",
        })
    if not cost_ok:
        regression = True
        out["reasons"].append(
            f"cost ratio mean/p90/max {cost_ratio:.3f}/{cost_p90:.3f}/{cost_max:.3f} > {max_cost:.3f}")
        out["remediation"].append({
            "metric": "cost_ratio", "requirement": "REQ-RE-04",
            "finding": "actual cost exceeds target cap",
            "action": "reduce unnecessary loops or rerun within authorized budget envelope",
        })
    soft_exceeded = (cost_ratio > soft_ratio or cost_p90 > soft_ratio
                     or cost_max > soft_ratio)
    extension_auth = str(upgrade.get("extension_authorization") or "").strip()
    if budget_mode == "high" and soft_exceeded and not extension_auth:
        out["gates"]["soft_checkpoint"] = {
            "ok": False, "soft_ratio": soft_ratio, "target_ratio": target_ratio,
            "mean": cost_ratio, "p90": cost_p90,
            "reason": "cost above 2x soft checkpoint without extension_authorization",
        }
        out["remediation"].append({
            "metric": "extension_authorization",
            "requirement": "REQ-04-H-N",
            "finding": "high allowance exceeded soft checkpoint without recorded extension reason",
            "action": "record JIT extension reason/scope or stop within 2x checkpoint",
        })
        return finish("HOLD_INCOMPLETE")
    out["gates"].update({
        "correctness_noninferiority": {"ok": correctness_ok, "delta": deltas["correctness"],
                                        "margin": margin},
        "critical_errors_zero": {"ok": critical_ok, "value": U["critical_errors"]},
        "traceability": {"ok": trace_ok, "value": U["traceability"], "min": min_trace},
        "cost_ratio": {
            "ok": cost_ok, "mean": cost_ratio, "p90": cost_p90,
            "max": cost_max, "cap": max_cost, "track": budget_mode,
            "soft_checkpoint": {
                "value": soft_ratio, "target": target_ratio,
                "exceeded": soft_exceeded,
                "extension_authorization": extension_auth or None,
            },
        },
    })

    required_improvements = criteria.get("required_improvements") or []
    improvement_results = {}
    all_improvements = True
    for name in required_improvements:
        threshold = float((min_gain or {}).get(name, 0.0))
        delta = deltas_current.get(name)
        if delta is None:
            all_improvements = False
            improvement_results[name] = {"ok": False, "missing_metric": True}
            continue
        if delta < 0:
            regression = True
        passed = delta >= threshold
        all_improvements = all_improvements and passed
        improvement_results[name] = {
            "ok": passed, "delta_vs_current": delta, "required_gain": threshold,
        }
        if not passed:
            out["remediation"].append({
                "metric": name, "requirement": "REQ-RE-04",
                "finding": f"upgrade gain {delta:.4f} below target {threshold:.4f}",
                "action": f"run targeted evidence/coverage/actionability repair for {name} and compare again",
            })
    out["gates"]["required_improvements"] = {
        "ok": all_improvements, "metrics": improvement_results,
    }
    if regression:
        return finish("REGRESSION")
    if all_improvements:
        return finish("UPGRADE_EFFECTIVE")
    return finish("NO_IMPROVEMENT")


def cmd_init(args: argparse.Namespace) -> dict:
    out = Path(args.out)
    if (out / "protocol.json").exists() and not args.force:
        raise CliError("OUT_EXISTS", "protocol.json already exists; use --force", 2)
    out.mkdir(parents=True, exist_ok=True)
    for sub in ("results", "evidence", "reviews"):
        (out / sub).mkdir(exist_ok=True)
    protocol = {
        "schema_version": 1,
        "kind": "CKRSResearchEvalProtocol",
        "mission_id": args.mission_id or f"ckrs-research-eval-{time.strftime('%Y%m%d')}",
        "created_at": utc_now(),
        "baseline_arm": "current CKRS + toolchain",
        "reference_arm": "Native Codex",
        "strata": ["S1-closed-authoritative", "S2-open-web-professional",
                   "S3-conflict-miscitation", "S4-workspace-engineering"],
        "thresholds": _merge_thresholds(None),
        "budget_policy": {
            "standard": "1x native reference cost",
            "high_allowance": {
                "soft_x": 2.0, "target_x": 2.5, "hard_cap_x": 3.0,
                "requires_owner_or_task_opt_in": True,
            },
        },
        "mandatory": [
            "Use the same frozen tasks, model, host and tool permissions for every arm.",
            "Record host telemetry, raw artifact hashes and source locators; never trust self-reported counts alone.",
            "Use native multi-subagents with disjoint read-only scopes; Main is the single writer.",
            "Use blind randomised pairwise/evidence-grounded review; facts resolve to sources, not majority votes.",
            "Mark output TEST_ENV_ONLY until an independent acceptance authority says otherwise.",
        ],
        "commands": [
            "python scripts/research_eval.py baseline --input baseline-input.json --out <dir>",
            "python scripts/research_eval.py score --bundle result-bundle.json --out candidate-eval.json",
            "python scripts/research_eval.py compare --target upgrade_target.json --candidate candidate-eval.json --out comparison.json",
            "python scripts/research_eval.py verify --path upgrade_target.json",
        ],
    }
    protocol["protocol_digest"] = digest_obj(protocol)
    write_json(out / "protocol.json", protocol)
    return {"ok": True, "out": str(out.resolve()), "protocol_digest": protocol["protocol_digest"]}


def cmd_baseline(args: argparse.Namespace) -> dict:
    base, target = make_baseline(Path(args.input).resolve(), Path(args.out).resolve())
    return {"ok": True, "baseline_digest": base["baseline_digest"],
            "target_digest": target["target_digest"],
            "out": str(Path(args.out).resolve())}


def cmd_score(args: argparse.Namespace) -> dict:
    bundle_path = Path(args.bundle).resolve()
    bundle = read_json(bundle_path)
    result = score_bundle(bundle, base_dir=bundle_path.parent)
    write_json(Path(args.out).resolve(), result)
    return {"ok": True, "evaluation_digest": result["evaluation_digest"],
            "complete": result["complete"], "out": str(Path(args.out).resolve())}


def cmd_compare(args: argparse.Namespace) -> tuple[dict, int]:
    target = read_json(Path(args.target).resolve())
    candidate = read_json(Path(args.candidate).resolve())
    try:
        result = compare_target(target, candidate)
    except CliError as exc:
        if exc.code in {"DIGEST_MISMATCH", "DIGEST_MISSING"}:
            payload = {
                "ok": False, "verdict": "HOLD_TAMPERED",
                "error": {"code": exc.code, "message": exc.message},
            }
            return payload, 3
        raise
    write_json(Path(args.out).resolve(), result)
    return {"ok": result["ok"], "verdict": result["verdict"],
            "comparison_digest": result["comparison_digest"],
            "out": str(Path(args.out).resolve())}, 0


def cmd_verify(args: argparse.Namespace) -> tuple[dict, int]:
    path = Path(args.path).resolve()
    doc = read_json(path)
    try:
        digest = verify_self_digest(doc)
    except CliError as exc:
        return {"ok": False, "error": {"code": exc.code, "message": exc.message}}, exc.exit_code
    extra: dict = {}
    if doc.get("kind") == "CKRSResearchEvalUpgradeTarget":
        bpath = path.parent / "baseline.json"
        if bpath.is_file():
            try:
                base_doc = read_json(bpath)
                base_digest = verify_self_digest(base_doc, "CKRSResearchEvalBaseline")
                if base_digest != doc.get("baseline_digest"):
                    raise CliError("DIGEST_MISMATCH",
                                   "target baseline_digest does not match sibling baseline.json", 3)
                checked = []
                for src in base_doc.get("sources") or []:
                    if not isinstance(src, dict) or not is_hex64(src.get("sha256")):
                        raise CliError("SCHEMA_INVALID", "baseline source invalid", 2)
                    target = confined_source(path.parent, str(src.get("path") or ""))
                    actual = sha256_file(target)
                    if actual != src["sha256"]:
                        raise CliError("DIGEST_MISMATCH",
                                       f"baseline source {src.get('id')} hash mismatch", 3)
                    checked.append(src.get("id"))
                extra = {"baseline_rechecked": True, "baseline_sources_ok": checked}
            except CliError as exc:
                return {"ok": False, "error": {"code": exc.code, "message": exc.message}}, exc.exit_code
        else:
            return {"ok": False, "error": {
                "code": "EVIDENCE_MISSING",
                "message": "sibling baseline.json required to verify target source hashes",
            }}, 2
    return {"ok": True, "kind": doc.get("kind"), "digest": digest, **extra}, 0


def cmd_check_tree(args: argparse.Namespace) -> tuple[dict, int]:
    root = Path(args.root).resolve()
    if not root.is_dir():
        raise CliError("SOURCE_MISSING", f"tree root missing: {root}", 2)
    patterns = (
        "GITHUB-" + "REPO_SHW097", "ghp" + "_", "github" + "_pat_",
        "BEGIN PRIVATE " + "KEY", "Authorization: " + "Bearer",
        "C:" + "\\Users\\user\\", "C:" + "\\Projects\\Agent_Workspace\\",
    )
    hits = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or ".git" in p.parts:
            continue
        if "__pycache__" in p.parts or p.suffix.lower() in {".pyc", ".pyo"}:
            continue
        if ".pytest_cache" in p.parts:
            continue
        if "tests" in p.parts:
            continue
        if p.stat().st_size > MAX_JSON_BYTES:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pat in patterns:
            if pat.lower() in text.lower():
                hits.append({"path": p.relative_to(root).as_posix(), "pattern": pat})
                break
    if hits:
        return {"ok": False, "hits": hits[:200]}, 3
    return {"ok": True, "root": str(root), "files_scanned": sum(
        1 for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)}, 0


def cmd_target(args: argparse.Namespace) -> tuple[dict, int]:
    target = read_json(Path(args.target).resolve())
    try:
        digest = verify_self_digest(target, "CKRSResearchEvalUpgradeTarget")
    except CliError as exc:
        return {"ok": False, "error": {"code": exc.code, "message": exc.message}}, exc.exit_code
    payload = {
        "ok": True,
        "mission_id": target.get("mission_id"),
        "target_digest": digest,
        "claim_scope": target.get("claim_scope"),
        "evidence_level": target.get("evidence_level"),
        "native": target.get("native"),
        "current": target.get("current"),
        "reference": target.get("reference"),
        "deficits": target.get("deficits") or [],
        "gates": target.get("criteria") or {},
        "required_matrix": target.get("required_matrix") or {},
        "track_policy": target.get("track_policy") or {},
        "limitations": target.get("limitations") or [],
    }
    if args.out:
        write_json(Path(args.out).resolve(), payload)
    return payload, 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="research_eval.py")
    sp = p.add_subparsers(dest="cmd", required=True)
    q = sp.add_parser("init")
    q.add_argument("--out", required=True)
    q.add_argument("--mission-id")
    q.add_argument("--force", action="store_true")
    q = sp.add_parser("baseline")
    q.add_argument("--input", required=True)
    q.add_argument("--out", required=True)
    q = sp.add_parser("score")
    q.add_argument("--bundle", required=True)
    q.add_argument("--out", required=True)
    q = sp.add_parser("compare")
    q.add_argument("--target", required=True)
    q.add_argument("--candidate", required=True)
    q.add_argument("--out", required=True)
    q = sp.add_parser("verify")
    q.add_argument("--path", required=True)
    q = sp.add_parser("target")
    q.add_argument("--target", required=True)
    q.add_argument("--out")
    q = sp.add_parser("check-tree")
    q.add_argument("--root", required=True)
    return p


def main(argv: list[str] | None = None) -> int:
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:  # noqa: BLE001
                pass
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "init":
            payload, code = cmd_init(args), 0
        elif args.cmd == "baseline":
            payload, code = cmd_baseline(args), 0
        elif args.cmd == "score":
            payload, code = cmd_score(args), 0
        elif args.cmd == "compare":
            payload, code = cmd_compare(args)
        elif args.cmd == "target":
            payload, code = cmd_target(args)
        elif args.cmd == "check-tree":
            payload, code = cmd_check_tree(args)
        else:
            payload, code = cmd_verify(args)
    except CliError as exc:
        payload = {"ok": False, "error": {"code": exc.code, "message": exc.message}}
        code = exc.exit_code
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return int(code)


if __name__ == "__main__":
    raise SystemExit(main())
