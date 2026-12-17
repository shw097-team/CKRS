#!/usr/bin/env python3
"""Build the frozen pre-upgrade BaselineInput from copied V2/V3 evidence.

The copied evidence files are the canonical bytes used for hashing. This script
does not claim new runs; it only normalizes the historical observations.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "evidence"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    files = [
        ("V2-SUMMARY", "evidence/v2-results-summary.json", "RFCBenchmarkV2", "result_summary"),
        ("V2-PROTOCOL", "evidence/v2-protocol.md", "RFCBenchmarkV2", "protocol"),
        ("V3-SUMMARY", "evidence/v3-results-summary.json", "BestEffortV3", "result_summary"),
        ("V3-PROTOCOL", "evidence/v3-protocol.md", "BestEffortV3", "protocol_cost"),
    ]
    sources = []
    for sid, rel, benchmark, role in files:
        p = HERE / rel
        sources.append({
            "id": sid, "path": rel, "fallback_id": sid,
            "benchmark": benchmark, "role": role,
            "bytes": p.stat().st_size, "sha256": sha(p),
        })
    # Canonical evidence is copied under pre-upgrade/evidence; source paths in
    # BaselineInput are relative to the input file (pre-upgrade/).
    native_ratio = 1.0
    old_ratio = round(27 / 15, 6)
    current_ratio = round(36 / 15, 6)
    old_chars_ratio = round(90875 / 45019, 6)
    current_chars_ratio = round(99250 / 45019, 6)
    data = {
        "schema_version": 1,
        "kind": "CKRSResearchEvalBaselineInput",
        "mission_id": "CKRS-PREUPGRADE-TARGET-2026.12.17",
        "captured_at": "2026-12-17T00:00:00Z",
        "evidence_level": "TEST_ENV_ONLY_LEGACY_SUMMARY",
        "task_suite": {
            "id": "CKRS-PREUPGRADE-V2-V3-2026.12.16",
            "task_count": 7,
            "benchmarks": ["RFCBenchmarkV2(6)", "BestEffortV3(1)"],
            "repeats": {"V2": 2, "V3": 1},
            "strata": ["S1-closed-authoritative", "S2-longform-open"],
            "description": "Frozen pre-upgrade evidence only; less than the 48-task four-stratum production graduation suite.",
        },
        "sources": sources,
        "arms": [
            {"arm_id": "NATIVE-B0", "role": "native",
             "version": "Codex Native (V2/V3 B0)", "toolchain": ["native-codex"],
             "budget_mode": "standard"},
            {"arm_id": "CURRENT-CKRS-0.2.2-QMD", "role": "current",
             "version": "CKRS v0.2.2 + QMD 2.9.0",
             "toolchain": ["ckrs@4199fbfa08798239558e86c3fbb408e0edd76b64", "qmd-2.9.0"],
             "budget_mode": "standard"},
            {"arm_id": "REFERENCE-CKRS-0.2.1", "role": "reference",
             "version": "CKRS v0.2.1 + QMD",
             "toolchain": ["ckrs@v0.2.1", "qmd-2.9.0"],
             "budget_mode": "standard"},
        ],
        "observations": [
            {"arm_id": "NATIVE-B0", "source_id": "V3-SUMMARY",
             "metric": "v3_open_longform_quality", "value": 31, "max": 32,
             "note": "Single task, n=1, only judge-2 completed; exploratory ceiling."},
            {"arm_id": "CURRENT-CKRS-0.2.2-QMD", "source_id": "V3-SUMMARY",
             "metric": "v3_open_longform_quality", "value": 32, "max": 32,
             "note": "Same single-judge ceiling; not a significant superiority claim."},
            {"arm_id": "REFERENCE-CKRS-0.2.1", "source_id": "V3-SUMMARY",
             "metric": "v3_open_longform_quality", "value": 32, "max": 32,
             "note": "Historical reference arm."},
            {"arm_id": "NATIVE-B0", "source_id": "V2-SUMMARY",
             "metric": "v2_closed_corpus_quality", "value": 48.0, "max": 48,
             "note": "Native reached ceiling on six-task closed corpus."},
            {"arm_id": "CURRENT-CKRS-0.2.2-QMD", "source_id": "V2-SUMMARY",
             "metric": "v2_closed_corpus_quality", "value": 46.75, "max": 48,
             "note": "Mean of two repeats; still below native on closed corpus."},
            {"arm_id": "REFERENCE-CKRS-0.2.1", "source_id": "V2-SUMMARY",
             "metric": "v2_closed_corpus_quality", "value": 46.25, "max": 48,
             "note": "Historical reference arm."},
            {"arm_id": "NATIVE-B0", "source_id": "V2-SUMMARY",
             "metric": "v2_quote_in_range_rate", "value": 0.9625, "max": 1.0,
             "note": "Objective quote-in-range rate, not full semantic entailment."},
            {"arm_id": "CURRENT-CKRS-0.2.2-QMD", "source_id": "V2-SUMMARY",
             "metric": "v2_quote_in_range_rate", "value": 0.933333, "max": 1.0,
             "note": "Objective citation check, pooled."},
            {"arm_id": "REFERENCE-CKRS-0.2.1", "source_id": "V2-SUMMARY",
             "metric": "v2_quote_in_range_rate", "value": 0.960396, "max": 1.0,
             "note": "Objective citation check, pooled."},
        ],
        "cost_observations": [
            {"arm_id": "NATIVE-B0", "source_id": "V3-PROTOCOL",
             "metric": "v3_wall_minutes", "value": 15, "unit": "min",
             "ratio_to_native": native_ratio},
            {"arm_id": "REFERENCE-CKRS-0.2.1", "source_id": "V3-PROTOCOL",
             "metric": "v3_wall_minutes", "value": 27, "unit": "min",
             "ratio_to_native": old_ratio},
            {"arm_id": "CURRENT-CKRS-0.2.2-QMD", "source_id": "V3-PROTOCOL",
             "metric": "v3_wall_minutes", "value": 36, "unit": "min",
             "ratio_to_native": current_ratio},
            {"arm_id": "NATIVE-B0", "source_id": "V3-PROTOCOL",
             "metric": "v3_report_chars", "value": 45019, "unit": "chars",
             "ratio_to_native": 1.0},
            {"arm_id": "REFERENCE-CKRS-0.2.1", "source_id": "V3-PROTOCOL",
             "metric": "v3_report_chars", "value": 90875, "unit": "chars",
             "ratio_to_native": old_chars_ratio},
            {"arm_id": "CURRENT-CKRS-0.2.2-QMD", "source_id": "V3-PROTOCOL",
             "metric": "v3_report_chars", "value": 99250, "unit": "chars",
             "ratio_to_native": current_chars_ratio},
            {"arm_id": "NATIVE-B0", "source_id": "V2-SUMMARY",
             "metric": "v2_index_setup_seconds", "value": 0.0, "unit": "s",
             "note": "No prebuilt index."},
            {"arm_id": "REFERENCE-CKRS-0.2.1", "source_id": "V2-SUMMARY",
             "metric": "v2_index_setup_seconds", "value": 1.182, "unit": "s"},
            {"arm_id": "CURRENT-CKRS-0.2.2-QMD", "source_id": "V2-SUMMARY",
             "metric": "v2_index_setup_seconds", "value": 40.026, "unit": "s"},
        ],
        "thresholds": {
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
        },
        "track_policy": {
            "standard_efficiency": {
                "enabled": True, "default": True, "max_cost_ratio": 1.0,
            },
            "high_allowance": {
                "enabled": True, "requires_opt_in": True,
                "soft_ratio": 2.0, "target_ratio": 2.5, "hard_ratio": 3.0,
                "ratio_rule": "mean<=hard and p90<=hard and max<=hard",
            },
            "cross_track_claim_forbidden": True,
        },
        "known_strengths": [
            "Current v0.2.2+QMD had 32/32 on the single V3 best-effort task versus 31/32 native.",
            "Current evidence showed no critical errors in the V3 sample and 0.9333 V2 quote-in-range rate.",
        ],
        "known_deficits": [
            "V2 closed corpus: current 46.75/48 is 1.25 raw points (2.60pp) below native 48/48.",
            "V3 relied on one task, n=1 per arm, one completed judge, and a 23/24 rubric cell ceiling; not statistically decisive.",
            "Current V3 wall time ~2.4x native and report chars ~2.204x native; standard efficiency gate is not met.",
            "Prior summaries lack typed claim coverage, breadth/depth tree, traceability and host token/tool telemetry.",
            "V2 setup index time was 40.026s for v0.2.2+QMD versus 0s for native on-demand lookup.",
            "The current plugin CLI v0.2.1 reproduced default cost/subagent/experiment EXHAUSTED behavior before new upgrade implementation.",
        ],
        "limitations": [
            "Historical summary evidence only; values normalized per source max.",
            "No unmeasured cost is zero-filled.",
            "V2 and V3 are different scales/suites and are recorded as separate observations.",
            "All data is TEST_ENV_ONLY and not independent qualification.",
        ],
    }
    out = HERE / "baseline-input.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
