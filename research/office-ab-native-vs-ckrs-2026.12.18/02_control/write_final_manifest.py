import datetime
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data = Path(r"<AUTHORIZED_CORPUS_ROOT>")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


key = {
    "final_report": "05_report/FINAL_REPORT.md",
    "metrics": "05_report/metrics.json",
    "answers_scored": "05_report/answers_scored.json",
    "questions": "00_protocol/questions.json",
    "gold_frozen_original": "00_protocol/gold.json",
    "gold_corrected_erratum": "04_judging/errata/gold_v2_corrected.json",
    "errata": "04_judging/errata/ERRATA.json",
    "scoring_rubric": "00_protocol/scoring_rubric.json",
    "protocol": "00_protocol/PROTOCOL.md",
    "route_audit": "00_protocol/ROUTE_AUDIT.md",
    "isolation_log": "02_control/ISOLATION_LOG.md",
    "integrity_before": "02_control/integrity_before.json",
    "integrity_after": "02_control/integrity_after.json",
    "blinding_map": "04_judging/blinding-map.json",
    "judge1_initial": "04_judging/raw/judge-1.json",
    "judge2_initial": "04_judging/raw/judge-2.json",
    "locator_judge1": "04_judging/raw/evidence-locator-judge-1.json",
    "locator_judge2": "04_judging/raw/evidence-locator-judge-2.json",
    "usability_judge1": "04_judging/raw/usability-judge-1.json",
    "usability_judge2": "04_judging/raw/usability-judge-2.json",
    "aggregate_script": "02_control/aggregate.py",
}
files = []
for k, rel in key.items():
    p = root / rel
    files.append({"key": k, "path": str(p), "bytes": p.stat().st_size, "sha256": sha(p)})
files.append({"key": "corpus_manifest", "path": str(data / "CORPUS_MANIFEST.json"), "bytes": (data / "CORPUS_MANIFEST.json").stat().st_size, "sha256": sha(data / "CORPUS_MANIFEST.json")})
m = json.loads((root / "05_report" / "metrics.json").read_text(encoding="utf-8"))
out = {
    "schema_version": 1,
    "kind": "office_ab_final_manifest",
    "created_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    "status": "COMPLETE",
    "control_root_workspace": str(root),
    "authorized_data_root": str(data),
    "valid_runs": 24,
    "invalidated_attempts_excluded": 2,
    "pilot_v1_excluded": 6,
    "key_files": files,
    "headline": {
        "native_total_mean": m["by_arm"]["native"]["total_score"]["mean"],
        "ckrs_total_mean": m["by_arm"]["ckrs"]["total_score"]["mean"],
        "paired_total_diff": m["paired_effects"]["total_score"]["mean_diff_ckrs_minus_native"],
        "paired_total_ci95": m["paired_effects"]["total_score"]["bootstrap_95ci"],
        "native_tokens_mean": m["by_arm"]["native"]["cost"]["total_tokens"]["mean"],
        "ckrs_tokens_mean": m["by_arm"]["ckrs"]["cost"]["total_tokens"]["mean"],
        "native_duration_mean_ms": m["by_arm"]["native"]["cost"]["duration_ms"]["mean"],
        "ckrs_duration_mean_ms": m["by_arm"]["ckrs"]["cost"]["duration_ms"]["mean"],
        "ckrs_route_success": "12/12",
        "critical_errors_both": 0,
    },
}
(root / "05_report" / "FINAL_MANIFEST.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps({"report_sha": sha(root / "05_report" / "FINAL_REPORT.md"), "manifest_sha": sha(root / "05_report" / "FINAL_MANIFEST.json")}, ensure_ascii=False))
