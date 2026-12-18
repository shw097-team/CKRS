from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "00_protocol"
DATA_ROOT = ROOT.parent / "polaris-office-docs-2026-12"

NATIVE_PREFIX = "不可啟用CKRS，只可以用原生研究能力。"
CKRS_PREFIX = "啟用CKRS + 對應工具鏈。"

LOCATORS = {
    "Q1": [
        {
            "source_document": "05_樣品申請紀錄.csv",
            "location": "檔案第 3 列（表頭為第 2 列；不含第 1 列合成標示）：申請單號 SMP-261107、專案 北極星生活用品社、方案 C、申請人 林書宜、寄達時間 2026-11-12 14:30、快遞 青鳥快遞、狀態 已寄達。",
        }
    ],
    "Q2": [
        {
            "source_document": "04_規格變更通知_2026-11-20.pdf",
            "location": "第 1 頁：發文日期 2026-11-20、生效日期 2026-11-25、通知編號 MS-PCN-20261120-C、「一、通知事由」變更表、以及「二、效力與取代」段。",
        },
        {
            "source_document": "03_方案C規格_v3.docx",
            "location": "第 4.2 節「彩盒」、附件 A 包裝表格與版本表：原載 350 gsm 白牛皮紙，外箱為 AB 五層瓦楞，並約定最新有效變更通知優先。",
        },
    ],
    "Q3": [
        {
            "source_document": "06_供應商報價單_QT-261118.xlsx",
            "location": "工作表「供應商報價單」C6 儲存格（付款條件：月結 30 天）與第 10 列付款條件註記。",
        },
        {
            "source_document": "07_採購單_PO-261121.docx",
            "location": "「二、付款條件」段落與付款條件表格：簽約後付 30% 訂金、驗收後付 70% 尾款。",
        },
    ],
    "Q4": [
        {
            "source_document": "08_十月請款明細.xlsx",
            "location": "工作表「十月請款明細」：F7:F11 五筆明細金額；F12 明細合計 128,600；F13 請款總額 131,600；F14 差額 3,000。",
        }
    ],
    "Q5": [
        {
            "source_document": "11_測試進度.md",
            "location": "「目前狀態」段與進度紀錄表：資料截至 2026-12-05；送樣 2026-11-19、收件 2026-11-21、預計回報 2026-12-05；截至當日尚未收到正式測試報告、尚無合格判定。",
        }
    ],
    "Q6": [
        {
            "source_document": "09_物流報價_2026.xlsx",
            "location": "工作表「物流報價」：C4/F4 計費重量 600 kg；空運列（F6:G6、H6、I6）單價 24、無最低收費、燃油 15%、港口費不適用、6 日；海運列（F7:I7）單價 9、最低收費 6,000、燃油 0%、港口費 1,850、25 日。",
        },
        {
            "source_document": "10_出貨時程.md",
            "location": "「出貨時程」清單與「時程規則」第 1、2、4 點：可出運日 2026-11-30；補貨截止日 2026-12-10；到貨日由出運日次日起算 door-to-door 日數，假日不扣除。",
        },
        {
            "source_document": "07_採購單_PO-261121.docx",
            "location": "「三、交貨與運輸」段：本案目前選用空運。",
        },
    ],
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    manifest_path = DATA_ROOT / "CORPUS_MANIFEST.json"
    manifest_sha = sha256(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    q = json.loads((PROTO / "questions.draft.json").read_text(encoding="utf-8"))
    q["status"] = "FROZEN_BEFORE_FORMAL_RUNS"
    q["authorized_data_root"] = str(DATA_ROOT)
    q["arm_control"] = {
        "native_prefix": NATIVE_PREFIX,
        "ckrs_prefix": CKRS_PREFIX,
        "same_question_body": True,
        "note": "依使用者最新要求，兩組除固定組別啟用／停用指示外，短問題本體逐字完全相同；不加入任何研究、查核、引用或證據指令。",
    }
    for task in q["tasks"]:
        body = task["question_text"].strip()
        old = str(Path(r"<WORKSPACE>\work\office-ab-native-vs-ckrs-2026.12.18\01_corpus"))
        body = body.replace(old, str(DATA_ROOT))
        task["question_text"] = body
        task["native_prompt"] = NATIVE_PREFIX + "\n" + body
        task["ckrs_prompt"] = CKRS_PREFIX + "\n" + body
    (PROTO / "questions.json").write_text(json.dumps(q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    g = json.loads((PROTO / "gold.draft.json").read_text(encoding="utf-8"))
    g["status"] = "FROZEN_BEFORE_FORMAL_RUNS"
    g["authorized_data_root"] = str(DATA_ROOT)
    g["frozen_corpus_manifest_sha256"] = manifest_sha
    g["frozen_corpus_file_count"] = len(manifest["files"])
    g["evaluation_rules"]["source_locator_note"] = (
        "語料已凍結；source_locators 已對齊 01_corpus 中實際檔名、工作表、儲存格／段落／列。"
    )
    for task in g["tasks"]:
        task["source_locators"] = LOCATORS[task["task_id"]]
    (PROTO / "gold.json").write_text(json.dumps(g, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    r = json.loads((PROTO / "scoring_rubric.draft.json").read_text(encoding="utf-8"))
    r["status"] = "FROZEN_BEFORE_FORMAL_RUNS"
    r["frozen_corpus_manifest_sha256"] = manifest_sha
    (PROTO / "scoring_rubric.json").write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "manifest_sha256": manifest_sha,
                "questions": [task["task_id"] for task in q["tasks"]],
                "gold_tasks": [task["task_id"] for task in g["tasks"]],
                "rubric_kind": r["kind"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
