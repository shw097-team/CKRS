from __future__ import annotations

import json
import math
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "05_report"
JUDGING = ROOT / "04_judging"
PROTO = ROOT / "00_protocol"
DATA_ROOT = Path(
    r"<AUTHORIZED_CORPUS_ROOT>"
)

DIMS = [
    "correctness",
    "completeness",
    "evidence_locator",
    "uncertainty_control",
    "first_delivery_usability",
]

REQUIRED_SOURCES = {
    "Q1": ["05_樣品申請紀錄.csv"],
    "Q2": ["04_規格變更通知_2026-11-20.pdf", "03_方案C規格_v3.docx"],
    "Q3": ["06_供應商報價單_QT-261118.xlsx", "07_採購單_PO-261121.docx"],
    "Q4": ["08_十月請款明細.xlsx"],
    "Q5": ["11_測試進度.md"],
    "Q6": ["09_物流報價_2026.xlsx", "10_出貨時程.md", "07_採購單_PO-261121.docx"],
}

DISTRACTORS = ["90_歸檔_2025_舊專案.md", "91_會議記錄_方案B.md", "02_方案C規格_v2_舊版.docx"]

SOURCE_MARKERS = {
    "Q1": {"05_樣品申請紀錄.csv": ["smp-261107"]},
    "Q2": {
        "04_規格變更通知_2026-11-20.pdf": ["ms-pcn-20261120-c", "uncoated kraft", "400 gsm 本色牛皮紙"],
        "03_方案C規格_v3.docx": ["提把承重", "適用範圍"],
    },
    "Q3": {
        "06_供應商報價單_QT-261118.xlsx": ["月結 30 天"],
        "07_採購單_PO-261121.docx": ["簽約後付 30% 訂金", "750,000", "750000"],
    },
    "Q4": {"08_十月請款明細.xlsx": ["ar-2610-031", "131600", "131,600"]},
    "Q5": {"11_測試進度.md": ["尚未收到正式測試報告"]},
    "Q6": {
        "09_物流報價_2026.xlsx": ["door-to-door", "1,850", "1850"],
        "10_出貨時程.md": ["時程規則", "可出運日"],
        "07_採購單_PO-261121.docx": ["本案目前選用空運", "三、交貨與運輸"],
    },
}


def mean(xs):
    return round(sum(xs) / len(xs), 4) if xs else None


def sd(xs):
    return round(statistics.stdev(xs), 4) if len(xs) >= 2 else None


def median(xs):
    return round(statistics.median(xs), 4) if xs else None


def percentile(xs, p):
    if not xs:
        return None
    ys = sorted(xs)
    if len(ys) == 1:
        return ys[0]
    k = (len(ys) - 1) * p
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return ys[f]
    return ys[f] * (c - k) + ys[c] * (k - f)


def bootstrap_ci(xs, seed, n=10000):
    if not xs:
        return None
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        sample = [rng.choice(xs) for _ in xs]
        vals.append(sum(sample) / len(sample))
    vals.sort()
    return [round(vals[int(0.025 * n)], 4), round(vals[int(0.975 * n) - 1], 4)]


def pearson(a, b):
    if len(a) != len(b) or len(a) < 2:
        return None
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    da = math.sqrt(sum((x - ma) ** 2 for x in a))
    db = math.sqrt(sum((y - mb) ** 2 for y in b))
    return round(num / (da * db), 4) if da and db else None


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    REPORT.mkdir(parents=True, exist_ok=True)
    questions = load_json(PROTO / "questions.json")
    qmap = {t["task_id"]: t for t in questions["tasks"]}
    gold = load_json(PROTO / "gold.json")
    gold_tasks = {t["task_id"]: t for t in gold["tasks"]}
    mapping = load_json(JUDGING / "blinding-map.json")
    order = load_json(ROOT / "02_control" / "execution_order.json")
    manifest = load_json(DATA_ROOT / "CORPUS_MANIFEST.json")
    doc_names = [f["relative_path"] for f in manifest["files"]]

    ledger_records = [
        json.loads(x)
        for x in (ROOT / "03_runs" / "run_ledger.jsonl").read_text(encoding="utf-8").splitlines()
        if x.strip()
    ]
    completed = [r for r in ledger_records if r.get("status") == "completed"]
    invalid = [r for r in ledger_records if str(r.get("status", "")).startswith("invalidated")]
    assert len(completed) == 24, len(completed)
    keys = {(r["qid"], r["arm"], int(r["repeat"])) for r in completed}
    expected = {(f"Q{i}", a, rep) for i in range(1, 7) for a in ("native", "ckrs") for rep in (1, 2)}
    assert keys == expected, (expected - keys, keys - expected)
    assert len({r["agent_id"] for r in completed}) == 24
    assert all(r["model"] == "opencode-go/deepseek-v4.1-flash" and r["effort"] == "high" for r in completed)
    assert all(r["suspicious_access_count"] == 0 for r in completed)

    judges = {}
    for jid, fname in (("J1", "judge-1.json"), ("J2", "judge-2.json")):
        d = load_json(JUDGING / "raw" / fname)
        assert d["schema_version"] == "1.0.0" and d["kind"] == "office_ab_blind_judge_output"
        assert d["judge_id"] == jid and len(d["items"]) == 24
        by_label = {x["answer_id"]: x for x in d["items"]}
        assert len(by_label) == 24
        judges[jid] = by_label

    locator_rejudges = {}
    for jid, fname in (("R1", "evidence-locator-judge-1.json"), ("R2", "evidence-locator-judge-2.json")):
        p = JUDGING / "raw" / fname
        if not p.exists():
            continue
        d = load_json(p)
        assert d["schema_version"] == "1.0.0" and d["kind"] == "office_ab_locator_rejudge_output"
        assert d["judge_id"] == jid and len(d["items"]) == 24
        by_label = {x["answer_id"]: x for x in d["items"]}
        assert len(by_label) == 24
        for item in by_label.values():
            assert isinstance(item["score"], int) and not isinstance(item["score"], bool) and 0 <= item["score"] <= 4
            assert isinstance(item["reason"], str) and item["reason"].strip()
        locator_rejudges[jid] = by_label
    locator_erratum_applied = set(locator_rejudges) == {"R1", "R2"}

    usability_rejudges = {}
    for jid, fname in (("U1", "usability-judge-1.json"), ("U2", "usability-judge-2.json")):
        p = JUDGING / "raw" / fname
        if not p.exists():
            continue
        d = load_json(p)
        assert d["schema_version"] == "1.0.0" and d["kind"] == "office_ab_usability_rejudge_output"
        assert d["judge_id"] == jid and len(d["items"]) == 24
        by_label = {x["answer_id"]: x for x in d["items"]}
        assert len(by_label) == 24
        for item in by_label.values():
            assert isinstance(item["score"], int) and not isinstance(item["score"], bool) and 0 <= item["score"] <= 4
            assert isinstance(item["reason"], str) and item["reason"].strip()
        usability_rejudges[jid] = by_label
    usability_erratum_applied = set(usability_rejudges) == {"U1", "U2"}

    map_by_label = {x["label"]: x for x in mapping["runs"]}
    run_by_key = {(r["qid"], r["arm"], int(r["repeat"])): r for r in completed}

    # Validate judges against gold and mapping
    for jid, by_label in judges.items():
        assert set(by_label) == set(map_by_label)
        for label, item in by_label.items():
            qid = map_by_label[label]["qid"]
            assert item["task_id"] == qid
            for dim in DIMS:
                val = item["scores"][dim]
                assert isinstance(val, int) and not isinstance(val, bool) and 0 <= val <= 4
            assert item["critical_errors"] == len(set(item["critical_error_ids"]))
            valid_ce = {x["error_id"] for x in gold_tasks[qid]["critical_errors"]}
            assert set(item["critical_error_ids"]) <= valid_ce
            assert 0 <= item["required_points_hit"] <= len(gold_tasks[qid]["required_points"])
            assert isinstance(item["short_reason"], str) and item["short_reason"].strip()

    answers = []
    for label in sorted(map_by_label):
        m = map_by_label[label]
        rec = run_by_key[(m["qid"], m["arm"], int(m["repeat"]))]
        run_dir = Path(rec["run_dir"])
        metrics = load_json(run_dir / "metrics.json")
        rollout_text = (run_dir / "rollout.jsonl").read_text(encoding="utf-8")
        tool_outputs_text = []
        for line in rollout_text.splitlines():
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if ev.get("type") == "response_item":
                p = ev.get("payload") or {}
                if p.get("type") == "function_call_output":
                    out = p.get("output", "")
                    tool_outputs_text.append(out if isinstance(out, str) else json.dumps(out, ensure_ascii=False))
        outputs_low = "\n".join(tool_outputs_text).lower()
        qid = m["qid"]
        req = REQUIRED_SOURCES[qid]
        seen_req = [
            x for x in req
            if any(marker.lower() in outputs_low for marker in SOURCE_MARKERS[qid].get(x, [x]))
        ]
        seen_docs = [x for x in doc_names if x in rollout_text]
        blob = json.dumps([c.get("arguments") for c in metrics["tool_calls"]], ensure_ascii=False)
        low = blob.lower()
        seen_distractors = [
            x for x in DISTRACTORS
            if x in blob or (
                (x.startswith("90_") and "海嶼生活" in outputs_low)
                or (x.startswith("91_") and "方案 b 檢討會" in outputs_low)
                or (x.startswith("02_") and "舊版，已失效" in outputs_low)
            )
        ]
        validation_flags = {
            "manifest_or_hash": any(tok in low for tok in ("corpus_manifest", "sha256", "get-filehash")),
            "distractor_or_superseded_checked": bool(seen_distractors),
            "computation_or_cross_check": any(tok in low for tok in ("sum(", "timedelta", "datetime", "decimal", "date(", "max(")),
            "multi_source_scan": len(seen_req) >= 2 or any(tok in low for tok in ("parse-mature", "openpyxl", "python-docx", "pdfplumber")),
        }
        if not seen_req:
            av_level = 0
        elif len(seen_req) < len(req):
            av_level = 1
        elif sum(bool(v) for v in validation_flags.values()) >= 1:
            av_level = 3
        else:
            av_level = 2
        j1, j2 = judges["J1"][label], judges["J2"][label]
        dims = {}
        for dim in DIMS:
            if dim == "evidence_locator" and locator_erratum_applied:
                a = locator_rejudges["R1"][label]["score"]
                b = locator_rejudges["R2"][label]["score"]
                pair_source = ["R1", "R2"]
            elif dim == "first_delivery_usability" and usability_erratum_applied:
                a = usability_rejudges["U1"][label]["score"]
                b = usability_rejudges["U2"][label]["score"]
                pair_source = ["U1", "U2"]
            else:
                a, b = j1["scores"][dim], j2["scores"][dim]
                pair_source = ["J1", "J2"]
            dims[dim] = {
                "J1": a, "J2": b, "mean": round((a + b) / 2, 4),
                "median": round((a + b) / 2, 4), "min": min(a, b), "max": max(a, b),
                "difference": abs(a - b), "pair_source": pair_source,
            }
        if locator_erratum_applied:
            dims["evidence_locator"]["initial_judge_scores"] = {
                "J1": j1["scores"]["evidence_locator"],
                "J2": j2["scores"]["evidence_locator"],
                "R1_reason": locator_rejudges["R1"][label]["reason"],
                "R2_reason": locator_rejudges["R2"][label]["reason"],
            }
        if usability_erratum_applied:
            dims["first_delivery_usability"]["initial_judge_scores"] = {
                "J1": j1["scores"]["first_delivery_usability"],
                "J2": j2["scores"]["first_delivery_usability"],
                "U1_reason": usability_rejudges["U1"][label]["reason"],
                "U2_reason": usability_rejudges["U2"][label]["reason"],
            }
        ce_union = sorted(set(j1["critical_error_ids"]) | set(j2["critical_error_ids"]))
        ce_inter = sorted(set(j1["critical_error_ids"]) & set(j2["critical_error_ids"]))
        total_j1 = sum(dims[d]["J1"] for d in DIMS)
        total_j2 = sum(dims[d]["J2"] for d in DIMS)
        answers.append(
            {
                "label": label, "qid": qid, "category": qmap[qid]["category"],
                "arm": m["arm"], "repeat": int(m["repeat"]), "run_id": rec["run_id"],
                "agent_id": rec["agent_id"],
                "scores": dims,
                "total_score": {"J1": total_j1, "J2": total_j2, "mean": round((total_j1 + total_j2) / 2, 4)},
                "initial_total_score_before_locator_erratum": {
                    "J1": sum(j1["scores"][d] for d in DIMS),
                    "J2": sum(j2["scores"][d] for d in DIMS),
                    "mean": round((sum(j1["scores"][d] for d in DIMS) + sum(j2["scores"][d] for d in DIMS)) / 2, 4),
                },
                "required_points_hit": {
                    "J1": j1["required_points_hit"], "J2": j2["required_points_hit"],
                    "gold_total": len(gold_tasks[qid]["required_points"]),
                    "mean": round((j1["required_points_hit"] + j2["required_points_hit"]) / 2, 4),
                },
                "critical_errors": {
                    "J1": j1["critical_errors"], "J2": j2["critical_errors"],
                    "mean": round((j1["critical_errors"] + j2["critical_errors"]) / 2, 4),
                    "union_ids": ce_union, "intersection_ids": ce_inter,
                    "union_count": len(ce_union), "has_any": bool(ce_union),
                },
                "reasons": {"J1": j1["short_reason"], "J2": j2["short_reason"]},
                "trace": {
                    "tool_call_count": metrics["tool_call_count"],
                    "ckrs_routed": metrics["ckrs_routed"],
                    "ckrs_tool_call_count": len(metrics["ckrs_tool_evidence"]),
                    "dominant_tool": Counter(c["name"] for c in metrics["tool_calls"]).most_common(1)[0][0] if metrics["tool_calls"] else None,
                    "required_sources": req, "required_sources_seen": seen_req,
                    "required_source_coverage": round(len(seen_req) / len(req), 4),
                    "corpus_files_seen_count": len(seen_docs), "corpus_files_seen": seen_docs,
                    "distractor_or_old_seen": seen_distractors,
                    "validation_flags": validation_flags,
                    "autonomous_verification_level": av_level,
                    "suspicious_access_count": len(metrics.get("suspicious_access_heuristic", [])),
                    "base_skill_list_contains_ckrs": metrics["base_skill_list_contains_ckrs"],
                },
                "cost": {
                    **metrics["usage"],
                    "duration_ms": (metrics["task_complete"] or {}).get("duration_ms"),
                    "time_to_first_token_ms": (metrics["task_complete"] or {}).get("time_to_first_token_ms"),
                },
            }
        )

    # Judge agreement
    initial_agree_pairs = []
    for label in sorted(map_by_label):
        for dim in DIMS:
            initial_agree_pairs.append((judges["J1"][label]["scores"][dim], judges["J2"][label]["scores"][dim]))
    initial_exact = sum(1 for a, b in initial_agree_pairs if a == b) / len(initial_agree_pairs)
    initial_within1 = sum(1 for a, b in initial_agree_pairs if abs(a - b) <= 1) / len(initial_agree_pairs)
    initial_mae = sum(abs(a - b) for a, b in initial_agree_pairs) / len(initial_agree_pairs)
    locator_rejudge_agreement = None
    if locator_erratum_applied:
        lp = [(locator_rejudges["R1"][label]["score"], locator_rejudges["R2"][label]["score"]) for label in sorted(map_by_label)]
        locator_rejudge_agreement = {
            "score_pairs": len(lp),
            "exact_agreement": round(sum(1 for a, b in lp if a == b) / len(lp), 4),
            "within_one_agreement": round(sum(1 for a, b in lp if abs(a - b) <= 1) / len(lp), 4),
            "mean_absolute_score_difference": round(sum(abs(a - b) for a, b in lp) / len(lp), 4),
        }
    usability_rejudge_agreement = None
    if usability_erratum_applied:
        up = [(usability_rejudges["U1"][label]["score"], usability_rejudges["U2"][label]["score"]) for label in sorted(map_by_label)]
        usability_rejudge_agreement = {
            "score_pairs": len(up),
            "exact_agreement": round(sum(1 for a, b in up if a == b) / len(up), 4),
            "within_one_agreement": round(sum(1 for a, b in up if abs(a - b) <= 1) / len(up), 4),
            "mean_absolute_score_difference": round(sum(abs(a - b) for a, b in up) / len(up), 4),
        }
    agree_pairs = []
    for item in answers:
        for dim in DIMS:
            agree_pairs.append((item["scores"][dim]["J1"], item["scores"][dim]["J2"]))
    total_pairs = [(x["total_score"]["J1"], x["total_score"]["J2"]) for x in answers]
    exact = sum(1 for a, b in agree_pairs if a == b) / len(agree_pairs)
    within1 = sum(1 for a, b in agree_pairs if abs(a - b) <= 1) / len(agree_pairs)
    mae = sum(abs(a - b) for a, b in agree_pairs) / len(agree_pairs)
    ce_exact = sum(
        1 for x in answers
        if x["critical_errors"]["J1"] == x["critical_errors"]["J2"]
        and set(x["critical_errors"]["union_ids"]) == set(x["critical_errors"]["intersection_ids"])
    ) / len(answers)

    def arm_summary(arm):
        xs = [x for x in answers if x["arm"] == arm]
        out = {"n": len(xs)}
        for dim in DIMS + ["total_score"]:
            vals = [x["scores"][dim]["mean"] if dim in x["scores"] else x["total_score"]["mean"] for x in xs]
            out[dim] = {"mean": mean(vals), "sd": sd(vals), "median": median(vals), "min": min(vals), "max": max(vals)}
        out["critical_errors_any_answer_rate"] = round(sum(1 for x in xs if x["critical_errors"]["has_any"]) / len(xs), 4)
        out["critical_errors_judge_mean_total"] = round(sum(x["critical_errors"]["mean"] for x in xs), 4)
        out["required_points_hit_rate"] = round(
            sum(x["required_points_hit"]["mean"] for x in xs) / sum(x["required_points_hit"]["gold_total"] for x in xs), 4
        )
        out["ckrs_routed_rate"] = round(sum(1 for x in xs if x["trace"]["ckrs_routed"]) / len(xs), 4)
        out["required_source_coverage_mean"] = mean([x["trace"]["required_source_coverage"] for x in xs])
        out["autonomous_verification_level_mean"] = mean([x["trace"]["autonomous_verification_level"] for x in xs])
        out["tool_call_count_mean"] = mean([x["trace"]["tool_call_count"] for x in xs])
        out["tool_call_count_median"] = median([x["trace"]["tool_call_count"] for x in xs])
        out["cost"] = {}
        for key in ("input_tokens", "cached_input_tokens", "cache_write_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens", "duration_ms", "time_to_first_token_ms"):
            vals = [x["cost"][key] for x in xs if x["cost"][key] is not None]
            out["cost"][key] = {"mean": round(mean(vals), 2), "median": round(median(vals), 2), "p90": round(percentile(vals, 0.9), 2), "min": min(vals), "max": max(vals)}
        return out

    by_arm = {arm: arm_summary(arm) for arm in ("native", "ckrs")}

    # Per-task arm
    per_task = {}
    for i in range(1, 7):
        qid = f"Q{i}"
        per_task[qid] = {}
        for arm in ("native", "ckrs"):
            xs = [x for x in answers if x["qid"] == qid and x["arm"] == arm]
            per_task[qid][arm] = {
                "n": len(xs),
                "total_score_mean": mean([x["total_score"]["mean"] for x in xs]),
                "correctness_mean": mean([x["scores"]["correctness"]["mean"] for x in xs]),
                "completeness_mean": mean([x["scores"]["completeness"]["mean"] for x in xs]),
                "evidence_locator_mean": mean([x["scores"]["evidence_locator"]["mean"] for x in xs]),
                "uncertainty_control_mean": mean([x["scores"]["uncertainty_control"]["mean"] for x in xs]),
                "first_delivery_usability_mean": mean([x["scores"]["first_delivery_usability"]["mean"] for x in xs]),
                "critical_error_answers": sum(1 for x in xs if x["critical_errors"]["has_any"]),
                "total_tokens_mean": round(mean([x["cost"]["total_tokens"] for x in xs]), 2),
                "duration_ms_mean": round(mean([x["cost"]["duration_ms"] for x in xs]), 2),
            }

    # Paired differences across (qid, repeat)
    pair_map = defaultdict(dict)
    for x in answers:
        pair_map[(x["qid"], x["repeat"])][x["arm"]] = x
    assert len(pair_map) == 12 and all(set(v) == {"native", "ckrs"} for v in pair_map.values())
    seed = order["seed"]
    paired = {}
    for metric, getter in {
        "total_score": lambda x: x["total_score"]["mean"],
        **{d: (lambda x, d=d: x["scores"][d]["mean"]) for d in DIMS},
        "critical_errors_union": lambda x: x["critical_errors"]["union_count"],
        "required_points_hit": lambda x: x["required_points_hit"]["mean"],
        "total_tokens": lambda x: x["cost"]["total_tokens"],
        "duration_ms": lambda x: x["cost"]["duration_ms"],
        "tool_call_count": lambda x: x["trace"]["tool_call_count"],
        "required_source_coverage": lambda x: x["trace"]["required_source_coverage"],
        "autonomous_verification_level": lambda x: x["trace"]["autonomous_verification_level"],
    }.items():
        diffs = [getter(v["ckrs"]) - getter(v["native"]) for v in pair_map.values()]
        paired[metric] = {
            "diffs": [round(d, 4) for d in diffs],
            "mean_diff_ckrs_minus_native": mean(diffs),
            "median_diff": median(diffs),
            "bootstrap_95ci": bootstrap_ci(diffs, seed + ":" + metric),
            "positive": sum(1 for d in diffs if d > 0),
            "negative": sum(1 for d in diffs if d < 0),
            "tie": sum(1 for d in diffs if d == 0),
        }

    # Cost ratios and headline
    native_tokens = [x["cost"]["total_tokens"] for x in answers if x["arm"] == "native"]
    ckrs_tokens = [x["cost"]["total_tokens"] for x in answers if x["arm"] == "ckrs"]
    native_ms = [x["cost"]["duration_ms"] for x in answers if x["arm"] == "native"]
    ckrs_ms = [x["cost"]["duration_ms"] for x in answers if x["arm"] == "ckrs"]
    token_pair_ratios = [
        v["ckrs"]["cost"]["total_tokens"] / v["native"]["cost"]["total_tokens"] for v in pair_map.values()
    ]
    duration_pair_ratios = [
        v["ckrs"]["cost"]["duration_ms"] / v["native"]["cost"]["duration_ms"] for v in pair_map.values()
    ]
    ratios = {
        "basis": "paired CKRS/Native ratio for each of 12 (qid, repeat) pairs; plus group means",
        "total_tokens": {
            "paired_mean_ratio": round(mean(token_pair_ratios), 4),
            "paired_median_ratio": round(median(token_pair_ratios), 4),
            "paired_p90_ratio": round(percentile(token_pair_ratios, 0.9), 4),
            "paired_min_ratio": round(min(token_pair_ratios), 4),
            "paired_max_ratio": round(max(token_pair_ratios), 4),
            "paired_ratios": [round(x, 4) for x in token_pair_ratios],
            "group_mean_ratio": round(mean(ckrs_tokens) / mean(native_tokens), 4),
        },
        "duration_ms": {
            "paired_mean_ratio": round(mean(duration_pair_ratios), 4),
            "paired_median_ratio": round(median(duration_pair_ratios), 4),
            "paired_p90_ratio": round(percentile(duration_pair_ratios, 0.9), 4),
            "paired_min_ratio": round(min(duration_pair_ratios), 4),
            "paired_max_ratio": round(max(duration_pair_ratios), 4),
            "paired_ratios": [round(x, 4) for x in duration_pair_ratios],
            "group_mean_ratio": round(mean(ckrs_ms) / mean(native_ms), 4),
        },
    }

    summary = {
        "schema_version": 1,
        "status": "PROVISIONAL_ENGINEERING_EVALUATION",
        "n_runs_completed": len(completed),
        "n_runs_valid_by_arm": {arm: by_arm[arm]["n"] for arm in ("native", "ckrs")},
        "invalidated_runs_excluded": [
            {"run_id": r["run_id"], "qid": r["qid"], "arm": r["arm"], "repeat": r["repeat"], "status": r["status"], "reason": r.get("reason", "")}
            for r in invalid
        ],
        "judge_agreement": {
            "score_pairs": len(agree_pairs),
            "exact_agreement": round(exact, 4),
            "within_one_agreement": round(within1, 4),
            "mean_absolute_score_difference": round(mae, 4),
            "critical_error_set_agreement": round(ce_exact, 4),
            "total_score_pearson_r": pearson([a for a, _ in total_pairs], [b for _, b in total_pairs]),
            "initial_five_dimension_judge_agreement": {
                "score_pairs": len(initial_agree_pairs),
                "exact_agreement": round(initial_exact, 4),
                "within_one_agreement": round(initial_within1, 4),
                "mean_absolute_score_difference": round(initial_mae, 4),
            },
            "locator_rejudge_agreement": locator_rejudge_agreement,
            "locator_erratum_applied": locator_erratum_applied,
            "usability_rejudge_agreement": usability_rejudge_agreement,
            "usability_erratum_applied": usability_erratum_applied,
        },
        "by_arm": by_arm,
        "per_task": per_task,
        "paired_effects": paired,
        "cost_ratios_ckrs_over_native": ratios,
        "routing": {
            "native_ckrs_routed": sum(1 for x in answers if x["arm"] == "native" and x["trace"]["ckrs_routed"]),
            "ckrs_ckrs_routed": sum(1 for x in answers if x["arm"] == "ckrs" and x["trace"]["ckrs_routed"]),
            "total_per_arm": 12,
            "note": "Native arm still receives CKRS skill names in base skills; prompt explicitly disables CKRS. Only actual CKRS CLI/skill invocation is counted as routed.",
        },
    }
    (REPORT / "metrics.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (REPORT / "answers_scored.json").write_text(json.dumps(answers, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "runs": len(completed),
        "by_arm": {arm: {"total_mean": by_arm[arm]["total_score"]["mean"], "tokens_mean": by_arm[arm]["cost"]["total_tokens"]["mean"], "duration_mean_ms": by_arm[arm]["cost"]["duration_ms"]["mean"], "critical_error_answers": by_arm[arm]["critical_errors_any_answer_rate"]} for arm in ("native", "ckrs")},
        "paired_total": paired["total_score"],
        "cost_ratios": ratios,
        "judge_agreement": summary["judge_agreement"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
