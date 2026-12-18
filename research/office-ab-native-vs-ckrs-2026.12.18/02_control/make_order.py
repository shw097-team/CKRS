import json
import random
from pathlib import Path

root = Path(__file__).resolve().parents[1]
seed = "20261218-v2"
rng = random.Random(seed)
tasks = list(range(1, 7))
rng.shuffle(tasks)
pairs = [tasks[0:2], tasks[2:4], tasks[4:6]]
waves = []
idx = 1
for rep in (1, 2):
    for pair in pairs:
        cells = [(f"Q{q}", arm, rep) for q in pair for arm in ("native", "ckrs")]
        rng.shuffle(cells)
        wave = []
        for qid, arm, re in cells:
            wave.append({"run_id": f"R{idx:02d}", "qid": qid, "arm": arm, "repeat": re, "wave": len(waves) + 1})
            idx += 1
        waves.append(wave)
flat = [x for w in waves for x in w]
out = {
    "schema_version": 1,
    "seed": seed,
    "wave_policy": "6 waves of 4; each wave has 2 tasks x 2 arms; repeats separated",
    "runs": flat,
}
(root / "02_control" / "execution_order.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
for x in flat:
    print(x["run_id"], x["arm"], x["qid"], "r" + str(x["repeat"]), "W" + str(x["wave"]))
