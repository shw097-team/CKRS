from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "00_protocol"
JUDGING = ROOT / "04_judging"
ERRATA = JUDGING / "errata"
REJUDGE = JUDGING / "rejudge_package"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ERRATA.mkdir(parents=True, exist_ok=True)
    REJUDGE.mkdir(parents=True, exist_ok=True)
    original_path = PROTO / "gold.json"
    original = json.loads(original_path.read_text(encoding="utf-8"))
    corrected = json.loads(original_path.read_text(encoding="utf-8"))
    for task in corrected["tasks"]:
        if task["task_id"] == "Q4":
            task["source_locators"] = [
                {
                    "source_document": "08_十月請款明細.xlsx",
                    "location": "工作表「十月請款明細」：F7:F11 五筆明細金額；F12 明細合計 128,600；F14 請款總額 131,600；F15 差額 3,000。",
                }
            ]
        elif task["task_id"] == "Q6":
            task["source_locators"] = [
                {
                    "source_document": "09_物流報價_2026.xlsx",
                    "location": "工作表「物流報價」：C4/F4 計費重量 600 kg；表頭第 6 列；空運資料列 A7:H7（C7 單價 24、D7 無最低收費、E7 燃油 15%、F7 港口費不適用、G7 6 日）；海運資料列 A8:H8（C8 單價 9、D8 最低收費 6,000、E8 燃油 0%、F8 港口費 1,850、G8 25 日）。",
                },
                {
                    "source_document": "10_出貨時程.md",
                    "location": "「出貨時程」清單與「時程規則」第 1、2、4 點：可出運日 2026-11-30；補貨截止日 2026-12-10；到貨日由出運日次日起算 door-to-door 日數，假日不扣除。",
                },
                {
                    "source_document": "07_採購單_PO-261121.docx",
                    "location": "「三、交貨與運輸」段：本案目前選用空運。",
                },
            ]
    corrected["status"] = "POST_RUN_LOCATOR_ERRATUM_CORRECTED"
    corrected["erratum_note"] = "Only Q4 and Q6 source cell/row locators corrected after detecting mismatch against actual XLSX. No required points or critical errors changed."

    corrected_path = ERRATA / "gold_v2_corrected.json"
    corrected_path.write_text(json.dumps(corrected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.copy2(JUDGING / "blinded" / "answers.json", REJUDGE / "answers.json")
    shutil.copy2(corrected_path, REJUDGE / "gold_v2_corrected.json")

    rubric = json.loads((PROTO / "scoring_rubric.json").read_text(encoding="utf-8"))
    locator_rubric = {
        "schema_version": "1.0.0",
        "kind": "office_ab_evidence_locator_rejudge_rubric",
        "dimension": "evidence_locator",
        "definition": rubric["score_dimensions"]["evidence_locator"]["definition"],
        "scale": "integer 0-4",
        "anchors": rubric["score_dimensions"]["evidence_locator"]["anchors"],
        "instructions": [
            "Only score evidence_locator. Ignore correctness/completeness/uncertainty/usability except as they clarify whether claimed locators are genuinely present and sufficient.",
            "Use corrected gold_v2_corrected.json as source-locator truth.",
            "Do not infer arm/group, reward length, or reward tool self-report.",
            "Return every answer_id once with integer score 0-4 and a 1-2 sentence reason.",
        ],
        "output_schema": {
            "schema_version": "1.0.0",
            "kind": "office_ab_locator_rejudge_output",
            "judge_id": "string",
            "items": [{"answer_id": "string", "score": "integer 0-4", "reason": "string"}],
        },
    }
    (REJUDGE / "evidence_locator_rubric.json").write_text(
        json.dumps(locator_rubric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    erratum = {
        "schema_version": 1,
        "kind": "office_ab_scoring_erratum",
        "discovered_after_initial_blind_judging": True,
        "original_gold_sha256": sha(original_path),
        "corrected_gold_sha256": sha(corrected_path),
        "issue": "Q4 and Q6 cell/row locators in initial gold were shifted one row relative to actual XLSX.",
        "corrections": {
            "Q4": "F7:F11 items; F12 detail total; F14 invoice total; F15 difference",
            "Q6": "C4/F4 weight; header row 6; air row A7:H7; sea row A8:H8",
        },
        "unchanged": ["required_points", "critical_errors", "gold_answer_concise", "all other task locators"],
        "rejudge_scope": "evidence_locator for all 24 blinded answers using two fresh blind judges and corrected gold",
        "original_scores_retained": True,
    }
    (ERRATA / "ERRATA.json").write_text(json.dumps(erratum, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"corrected": str(corrected_path), "rejudge": str(REJUDGE), "erratum_sha256": sha(ERRATA / "ERRATA.json")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
