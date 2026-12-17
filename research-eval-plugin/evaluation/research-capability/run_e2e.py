#!/usr/bin/env python3
"""Run deterministic E2E smoke evidence for the additive research-eval plugin."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path


PLUGIN = Path(__file__).resolve().parents[2]
SKILL = PLUGIN / "plugin-dist/ckrs-research-eval/skills/ckrs-research-eval"
CLI = SKILL / "scripts/research_eval.py"
E2E = PLUGIN / "evidence/e2e"
REAL_TARGET = PLUGIN / "evaluation/research-capability/pre-upgrade/upgrade_target.json"
RAW_CONTENT = b"e2e raw snapshot\n"
SNAP = hashlib.sha256(RAW_CONTENT).hexdigest()


def run(args: list[str]) -> dict:
    proc = subprocess.run([sys.executable, "-B", str(CLI), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=60, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"CLI failed: {args}\n{proc.stdout}\n{proc.stderr}")
    return json.loads(proc.stdout)


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def make_bundle() -> dict:
    tasks = [
        {"task_id": "E1", "stratum": "S1", "weight": 1, "repeats": 1,
         "gold_points": [{"id": f"P{i}", "material": True} for i in range(1, 4)]},
        {"task_id": "E2", "stratum": "S2", "weight": 1, "repeats": 1,
         "gold_points": [{"id": f"P{i}", "material": True} for i in range(1, 4)]},
    ]
    arms = [
        {"arm_id": "N", "role": "native", "version": "Native", "toolchain": ["native"],
         "budget_mode": "standard"},
        {"arm_id": "C", "role": "current", "version": "0.2.2", "toolchain": ["qmd"],
         "budget_mode": "standard"},
        {"arm_id": "U", "role": "upgrade", "version": "e2e-fixture",
         "toolchain": ["ckrs", "research-eval"], "budget_mode": "high", "opt_in": True,
         "extension_authorization": "TEST_ENV_ONLY calibration owner/task opt-in for 2.5x"},
    ]
    runs = []

    def run_one(arm, task, correct_n, hits, depth, usability, usd):
        return {
            "run_id": f"{arm}-{task['task_id']}",
            "task_id": task["task_id"], "arm_id": arm, "repeat": 1,
            "status": "completed",
            "claims": [
                {"claim_id": f"{arm}-{task['task_id']}-{i}",
                 "point_id": f"P{i}", "material": True,
                 "verdict": "correct" if i <= correct_n else "unsupported",
                 "locator": f"fixture/{task['task_id']}.md:L{i}",
                 "source_snapshot_sha256": SNAP}
                for i in range(1, 4)],
            "coverage": [
                {"gold_id": f"P{i}", "hit": i <= hits,
                 "depth": depth if i <= hits else 0}
                for i in range(1, 4)],
            "usability": {"score": usability, "max": 5, "checks": ["decision"]},
            "cost": {"wall_seconds": 100 * usd, "tokens": int(1000 * usd),
                     "usd": usd, "searches": int(10 * usd), "opens": int(5 * usd)},
            "evidence": {"critical_errors": 0, "self_reported": False},
        }
    for task in tasks:
        runs.append(run_one("N", task, 2, 3, 1, 3, 1.0))
        runs.append(run_one("C", task, 2, 2, 2, 3, 0.8))
        runs.append(run_one("U", task, 3, 3, 3, 5, 2.5))
    return {
        "schema_version": 1, "kind": "CKRSResearchEvalBundle",
        "mission_id": "CKRS-RESEARCH-EVAL-E2E-2026.12.17",
        "provenance": {
            "mode": "formal", "captured_at": "2026-12-17T00:00:00Z",
            "raw_refs": [{"id": "E2E-RAW", "path": "raw/snapshot.txt",
                          "sha256": SNAP, "kind": "snapshot"}],
            "notes": ["Deterministic E2E fixture only; TEST_ENV_ONLY."],
        },
        "tasks": tasks, "arms": arms, "runs": runs,
    }


def main() -> int:
    E2E.mkdir(parents=True, exist_ok=True)
    # calibration target: 2 tasks/2 strata, so positive branch is testable.
    (E2E / "calibration-evidence").mkdir(parents=True, exist_ok=True)
    ev = E2E / "calibration-evidence" / "source.json"
    write(ev, {"fixture": True})
    sha = hashlib.sha256(ev.read_bytes()).hexdigest()
    baseline = {
        "schema_version": 1, "kind": "CKRSResearchEvalBaselineInput",
        "mission_id": "CALIBRATION", "evidence_level": "TEST_ENV_ONLY_FIXTURE",
        "captured_at": "2026-12-17T00:00:00Z",
        "sources": [{"id": "S", "path": "calibration-evidence/source.json",
                     "sha256": sha, "benchmark": "fixture", "role": "fixture"}],
        "arms": [
            {"arm_id": "N", "role": "native", "version": "Native", "toolchain": []},
            {"arm_id": "C", "role": "current", "version": "0.2.2", "toolchain": []},
        ],
        "observations": [
            {"arm_id": "N", "source_id": "S", "metric": "quality", "value": 31, "max": 32},
            {"arm_id": "C", "source_id": "S", "metric": "quality", "value": 32, "max": 32},
        ],
        "cost_observations": [],
        "thresholds": {
            "min_tasks": 2, "min_repeats": 1,
            "required_strata": ["S1", "S2"],
            "required_arms": ["native", "current", "upgrade"],
            "required_improvements": ["breadth", "depth", "overall_coverage", "usability"],
            "min_gain": {"breadth": 0.05, "depth": 0.05,
                         "overall_coverage": 0.05, "usability": 0.05},
            "max_cost_ratio": 3.0, "min_traceability": 0.9,
            "correctness_noninferiority_margin": -0.02,
            "critical_errors_zero": True,
        },
    }
    bpath = E2E / "calibration-baseline-input.json"
    write(bpath, baseline)
    cal_dir = E2E / "calibration"
    run(["baseline", "--input", str(bpath), "--out", str(cal_dir)])
    cal_target = cal_dir / "upgrade_target.json"
    bundle = make_bundle()
    raw_path = E2E / "raw" / "snapshot.txt"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_bytes(RAW_CONTENT)
    bpath2 = E2E / "candidate-bundle.json"
    write(bpath2, bundle)
    eval_path = E2E / "candidate-eval.json"
    run(["score", "--bundle", str(bpath2), "--out", str(eval_path)])
    cal_cmp = E2E / "calibration-comparison.json"
    cal_res = run(["compare", "--target", str(cal_target), "--candidate", str(eval_path),
                   "--out", str(cal_cmp)])
    assert cal_res["verdict"] == "UPGRADE_EFFECTIVE", cal_res

    # Real pre-upgrade target rejects the 2-task calibration candidate as incomplete.
    real_cmp = E2E / "real-target-incomplete-comparison.json"
    real_res = run(["compare", "--target", str(REAL_TARGET), "--candidate", str(eval_path),
                    "--out", str(real_cmp)])
    assert real_res["verdict"] == "HOLD_INCOMPLETE", real_res
    summary = {
        "ok": True, "submission_class": "TEST_ENV_ONLY",
        "calibration_verdict": cal_res["verdict"],
        "calibration_digest": cal_res["comparison_digest"],
        "real_target_verdict": real_res["verdict"],
        "real_target_digest": json.loads(REAL_TARGET.read_text(encoding="utf-8"))["target_digest"],
        "note": "Positive path uses a 2-task calibration target; real pre-upgrade target correctly holds an undersized candidate.",
    }
    write(E2E / "E2E-SUMMARY.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
