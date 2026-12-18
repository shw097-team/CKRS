from __future__ import annotations

import argparse
import hashlib
import json
import random
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SEED = json.loads((ROOT / "02_control" / "execution_order.json").read_text(encoding="utf-8"))["seed"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=str(ROOT / "03_runs" / "run_ledger.jsonl"))
    args = ap.parse_args()

    records = []
    for line in Path(args.ledger).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            if rec.get("status") == "completed":
                records.append(rec)

    if len(records) != 24:
        raise SystemExit(f"expected 24 completed records, got {len(records)}")
    keys = {(r["qid"], r["arm"], int(r["repeat"])) for r in records}
    expected = {(f"Q{i}", arm, rep) for i in range(1, 7) for arm in ("native", "ckrs") for rep in (1, 2)}
    if keys != expected:
        raise SystemExit(f"incomplete matrix; missing={sorted(expected-keys)} extra={sorted(keys-expected)}")

    tasks = json.loads((ROOT / "00_protocol" / "questions.json").read_text(encoding="utf-8"))["tasks"]
    qtext = {t["task_id"]: t["question_text"] for t in tasks}

    rng = random.Random(SEED)
    shuffled = list(records)
    rng.shuffle(shuffled)
    labels = [f"S{i:02d}" for i in range(1, 25)]

    out_dir = ROOT / "04_judging"
    blinded_dir = out_dir / "blinded"
    package_dir = out_dir / "judge_package"
    if out_dir.exists():
        # Only clear generated judging outputs, never protocol/runs.
        for p in (blinded_dir, package_dir):
            if p.exists():
                shutil.rmtree(p)
    blinded_dir.mkdir(parents=True, exist_ok=True)
    package_dir.mkdir(parents=True, exist_ok=True)

    mapping = {
        "schema_version": 1,
        "seed": SEED,
        "note": "PRIVATE: do not expose to blind judges or test agents.",
        "runs": [],
    }
    blinded_items = []
    for label, rec in zip(labels, shuffled):
        run_dir = Path(rec["run_dir"])
        answer_path = run_dir / "answer.txt"
        answer = answer_path.read_text(encoding="utf-8").strip()
        answer_sha = sha256(answer_path)
        item = {
            "label": label,
            "question_id": rec["qid"],
            "question": qtext[rec["qid"]],
            "answer": answer,
        }
        blinded_items.append(item)
        md = f"# {label}\n\n## 問題（{rec['qid']}）\n\n{qtext[rec['qid']]}\n\n## 受測回答\n\n{answer}\n"
        (blinded_dir / f"Answer-{label}.md").write_text(md, encoding="utf-8")
        mapping["runs"].append(
            {
                "label": label,
                "qid": rec["qid"],
                "arm": rec["arm"],
                "repeat": int(rec["repeat"]),
                "agent_id": rec["agent_id"],
                "run_id": rec["run_id"],
                "answer_sha256": answer_sha,
            }
        )

    (out_dir / "blinding-map.json").write_text(
        json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (blinded_dir / "answers.json").write_text(
        json.dumps({"schema_version": 1, "seed": SEED, "items": blinded_items}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    shutil.copy2(blinded_dir / "answers.json", package_dir / "answers.json")
    shutil.copy2(ROOT / "00_protocol" / "gold.json", package_dir / "gold.json")
    shutil.copy2(ROOT / "00_protocol" / "scoring_rubric.json", package_dir / "scoring_rubric.json")
    print(json.dumps({"labels": len(labels), "blinded_dir": str(blinded_dir), "package_dir": str(package_dir)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
