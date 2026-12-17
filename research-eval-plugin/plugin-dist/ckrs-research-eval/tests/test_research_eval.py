from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


PLUGIN = Path(__file__).resolve().parents[1]
SKILL_DIR = PLUGIN / "skills" / "ckrs-research-eval"
CLI = SKILL_DIR / "scripts" / "research_eval.py"
SKILL = SKILL_DIR / "SKILL.md"
RAW_CONTENT = b"verified raw snapshot fixture\n"
RAW_SHA = hashlib.sha256(RAW_CONTENT).hexdigest()


def run_cli(*args: str):
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), *map(str, args)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=45, check=False,
    )
    try:
        body = json.loads(proc.stdout)
    except Exception:
        body = None
    return proc, body


def make_bundle(*, upgrade_mode="high", opt_in=True, quality="good",
                cost_usd=2.5, include_upgrade=True, tasks=None,
                mode="formal", extension_authorization=None):
    if tasks is None:
        tasks = [
            {"task_id": "T1", "stratum": "S1", "weight": 1, "repeats": 1,
             "gold_points": [{"id": f"P{i}", "weight": 1, "material": True}
                             for i in range(1, 4)]},
            {"task_id": "T2", "stratum": "S2", "weight": 1, "repeats": 1,
             "gold_points": [{"id": f"P{i}", "weight": 1, "material": True}
                             for i in range(1, 4)]},
        ]
    arms = [
        {"arm_id": "N", "role": "native", "version": "native", "toolchain": ["native"],
         "budget_mode": "standard"},
        {"arm_id": "C", "role": "current", "version": "0.2.2", "toolchain": ["qmd"],
         "budget_mode": "standard"},
    ]
    if include_upgrade:
        arms.append({
            "arm_id": "U", "role": "upgrade", "version": "0.3.0-candidate",
            "toolchain": ["ckrs", "research-eval"],
            "budget_mode": upgrade_mode, "opt_in": opt_in,
            "extension_authorization": (
                extension_authorization
                if extension_authorization is not None
                else ("Owner opt-in for 2.5x high allowance" if opt_in else "")
            ),
        })
    runs = []
    snap = RAW_SHA if mode == "formal" else "c" * 64

    def one(arm_id, task, rep, correct_n, hits, depth, usability, usd):
        claims = [{
            "claim_id": f"{arm_id}-{task['task_id']}-r{rep}-C{i}",
            "point_id": f"P{i}", "material": True,
            "verdict": "correct" if i <= correct_n else "unsupported",
            "locator": f"raw/snapshot.txt:L{i}",
            "source_snapshot_sha256": snap,
        } for i in range(1, 4)]
        coverage = [{
            "gold_id": f"P{i}", "hit": i <= hits,
            "depth": depth if i <= hits else 0,
        } for i in range(1, 4)]
        return {
            "run_id": f"{arm_id}-{task['task_id']}-r{rep}",
            "task_id": task["task_id"], "arm_id": arm_id, "repeat": rep,
            "status": "completed",
            "claims": claims, "coverage": coverage,
            "usability": {"score": usability, "max": 5, "checks": ["decision"]},
            "cost": {"wall_seconds": 100 * usd, "tokens": int(1000 * usd),
                     "usd": usd, "searches": int(10 * usd), "opens": int(5 * usd)},
            "evidence": {"critical_errors": 0, "self_reported": False},
        }

    for t in tasks:
        for rep in range(1, t.get("repeats", 1) + 1):
            runs.append(one("N", t, rep, 2, 3, 1, 3, 1.0))
            runs.append(one("C", t, rep, 2, 2, 2, 3, 0.8))
            if include_upgrade:
                if quality == "good":
                    runs.append(one("U", t, rep, 3, 3, 3, 5, cost_usd))
                elif quality == "same_current":
                    runs.append(one("U", t, rep, 2, 2, 2, 3, cost_usd))
                elif quality == "regressed":
                    runs.append(one("U", t, rep, 1, 3, 3, 5, cost_usd))
                else:
                    raise AssertionError(quality)
    if mode == "formal":
        raw_refs = [{"id": "R1", "path": "raw/snapshot.txt", "sha256": RAW_SHA,
                     "kind": "snapshot"}]
    else:
        raw_refs = [{"ref": "fixture/raw.jsonl", "sha256": "d" * 64}]
    return {
        "schema_version": 1, "kind": "CKRSResearchEvalBundle",
        "mission_id": "eval-fixture",
        "provenance": {
            "mode": mode, "captured_at": "2026-12-17T00:00:00Z",
            "raw_refs": raw_refs,
        },
        "tasks": tasks, "arms": arms, "runs": runs,
    }


def write_json(path: Path, obj) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    if isinstance(obj, dict) and obj.get("kind") == "CKRSResearchEvalBundle":
        prov = obj.get("provenance") or {}
        if prov.get("mode") == "formal":
            for ref in prov.get("raw_refs") or []:
                if isinstance(ref, dict) and ref.get("path"):
                    rp = path.parent / ref["path"]
                    rp.parent.mkdir(parents=True, exist_ok=True)
                    rp.write_bytes(RAW_CONTENT)
    return path


def make_baseline_input(tmp_path: Path, *, min_tasks=2, min_repeats=1,
                        strata=None, evidence_level="TEST_ENV_ONLY_LEGACY_BASELINE"):
    ev = tmp_path / "evidence"
    ev.mkdir(exist_ok=True)
    source = ev / "summary.json"
    source.write_text('{"fixture":true}\n', encoding="utf-8")
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    return {
        "schema_version": 1,
        "kind": "CKRSResearchEvalBaselineInput",
        "mission_id": "eval-fixture",
        "captured_at": "2026-12-17T00:00:00Z",
        "evidence_level": evidence_level,
        "sources": [{"id": "S", "path": "evidence/summary.json", "sha256": sha,
                     "benchmark": "fixture", "role": "summary"}],
        "arms": [
            {"arm_id": "N", "role": "native", "version": "native", "toolchain": []},
            {"arm_id": "C", "role": "current", "version": "0.2.2", "toolchain": ["qmd"]},
            {"arm_id": "O", "role": "reference", "version": "0.2.1", "toolchain": []},
        ],
        "observations": [
            {"arm_id": "N", "source_id": "S", "metric": "quality", "value": 31, "max": 32},
            {"arm_id": "C", "source_id": "S", "metric": "quality", "value": 32, "max": 32},
            {"arm_id": "O", "source_id": "S", "metric": "quality", "value": 32, "max": 32},
        ],
        "cost_observations": [
            {"arm_id": "N", "source_id": "S", "metric": "wall_minutes", "value": 15,
             "unit": "min", "ratio_to_native": 1.0},
            {"arm_id": "C", "source_id": "S", "metric": "wall_minutes", "value": 36,
             "unit": "min", "ratio_to_native": 2.4},
        ],
        "thresholds": {
            "min_tasks": min_tasks, "min_repeats": min_repeats,
            "required_strata": strata or ["S1", "S2"],
            "required_arms": ["native", "current", "upgrade"],
            "required_improvements": ["breadth", "depth", "overall_coverage", "usability"],
            "min_gain": {"breadth": 0.05, "depth": 0.05,
                         "overall_coverage": 0.05, "usability": 0.05},
            "max_cost_ratio": 3.0, "min_traceability": 0.9,
            "correctness_noninferiority_margin": -0.02,
            "critical_errors_zero": True,
        },
        "track_policy": {
            "standard_efficiency": {"enabled": True, "default": True,
                                    "max_cost_ratio": 1.0},
            "high_allowance": {"enabled": True, "requires_opt_in": True,
                               "soft_ratio": 2.0, "target_ratio": 2.5,
                               "hard_ratio": 3.0,
                               "ratio_rule": "mean<=hard and p90<=hard and max<=hard"},
            "cross_track_claim_forbidden": True,
        },
        "known_strengths": ["fixture"],
        "known_deficits": ["fixture deficit"],
        "limitations": ["TEST_ENV_ONLY legacy summary"],
    }


def make_target(tmp_path: Path, **kwargs) -> Path:
    inp = write_json(tmp_path / "baseline-input.json", make_baseline_input(tmp_path, **kwargs))
    out = tmp_path / "target"
    proc, body = run_cli("baseline", "--input", inp, "--out", out)
    assert proc.returncode == 0 and body["ok"], (proc.stdout, proc.stderr)
    return out / "upgrade_target.json"


def scored(tmp_path: Path, bundle: dict, name="candidate") -> tuple[Path, Path]:
    bp = write_json(tmp_path / f"{name}-bundle.json", bundle)
    ep = tmp_path / f"{name}-eval.json"
    proc, body = run_cli("score", "--bundle", bp, "--out", ep)
    assert proc.returncode == 0 and body["ok"], (proc.stdout, proc.stderr)
    return bp, ep


def test_manifest_skill_and_cli_help():
    skill = SKILL.read_text(encoding="utf-8")
    assert skill.startswith("---\n")
    for token in ("研究能力實測", "upgrade target", "來源", "high_allowance",
                  "HOLD_TAMPERED", "check-tree"):
        assert token.lower() in skill.lower()
    plugin = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    assert plugin["name"] == "ckrs-research-eval" and plugin["version"] == "0.1.0"
    proc = subprocess.run([sys.executable, "-B", str(CLI), "--help"],
                          capture_output=True, text=True, timeout=15, check=False)
    assert proc.returncode == 0
    for cmd in ("init", "baseline", "score", "compare", "target", "verify", "check-tree"):
        assert cmd in proc.stdout


def test_init_creates_protocol_and_refuses_overwrite(tmp_path):
    out = tmp_path / "run"
    proc, body = run_cli("init", "--out", out, "--mission-id", "M1")
    assert proc.returncode == 0 and body["ok"]
    proto = json.loads((out / "protocol.json").read_text(encoding="utf-8"))
    assert proto["kind"] == "CKRSResearchEvalProtocol"
    assert proto["budget_policy"]["high_allowance"]["hard_cap_x"] == 3.0
    proc2, body2 = run_cli("init", "--out", out, "--mission-id", "M1")
    assert proc2.returncode != 0 and body2["error"]["code"] == "OUT_EXISTS"


def test_baseline_target_determinism_and_verification(tmp_path):
    target = make_target(tmp_path)
    proc, body = run_cli("verify", "--path", target)
    assert proc.returncode == 0 and body["kind"] == "CKRSResearchEvalUpgradeTarget"
    assert body["baseline_rechecked"] is True and body["baseline_sources_ok"] == ["S"]
    tdoc = json.loads(target.read_text(encoding="utf-8"))
    assert tdoc["native"]["metrics"]["quality"] == 31 / 32
    assert tdoc["current"]["metrics"]["quality"] == 1.0
    assert tdoc["deficits"] and tdoc["required_matrix"]["min_tasks"] == 2
    rb = tmp_path / "target-readback.json"
    proc, body = run_cli("target", "--target", target, "--out", rb)
    assert proc.returncode == 0 and body["ok"] and body["deficits"] == tdoc["deficits"]
    # same input regenerated later must have the same digest (no wall-clock in digest)
    out2 = tmp_path / "target2"
    proc, body2 = run_cli("baseline", "--input", tmp_path / "baseline-input.json",
                          "--out", out2)
    assert proc.returncode == 0 and body2["target_digest"] == body["target_digest"]
    # target copied without sibling baseline must not verify silently
    orphan = tmp_path / "orphan" / "upgrade_target.json"
    orphan.parent.mkdir()
    orphan.write_bytes(target.read_bytes())
    proc, body = run_cli("verify", "--path", orphan)
    assert proc.returncode != 0 and body["error"]["code"] == "EVIDENCE_MISSING"


def test_baseline_rejects_tamper_missing_path_and_verify_source(tmp_path):
    target = make_target(tmp_path)
    inp = json.loads((tmp_path / "baseline-input.json").read_text(encoding="utf-8"))
    inp["sources"][0]["sha256"] = "0" * 64
    bad = write_json(tmp_path / "bad-sha.json", inp)
    proc, body = run_cli("baseline", "--input", bad, "--out", tmp_path / "bad1")
    assert proc.returncode != 0 and body["error"]["code"] == "DIGEST_MISMATCH"
    inp = json.loads((tmp_path / "baseline-input.json").read_text(encoding="utf-8"))
    inp["sources"][0]["path"] = "../escape.json"
    bad = write_json(tmp_path / "bad-path.json", inp)
    proc, body = run_cli("baseline", "--input", bad, "--out", tmp_path / "bad2")
    assert proc.returncode != 0 and body["error"]["code"] == "PATH_ESCAPE"
    inp = json.loads((tmp_path / "baseline-input.json").read_text(encoding="utf-8"))
    inp.pop("captured_at", None)
    bad = write_json(tmp_path / "no-time.json", inp)
    proc, body = run_cli("baseline", "--input", bad, "--out", tmp_path / "bad3")
    assert proc.returncode != 0 and body["error"]["code"] == "SCHEMA_INVALID"
    inp = json.loads((tmp_path / "baseline-input.json").read_text(encoding="utf-8"))
    inp["sources"][0]["id"] = "../../escaped"
    bad = write_json(tmp_path / "bad-id.json", inp)
    proc, body = run_cli("baseline", "--input", bad, "--out", tmp_path / "bad4")
    assert proc.returncode != 0 and body["error"]["code"] == "SCHEMA_INVALID"
    # source mutation after target creation must be caught by verify
    copied = target.parent / "evidence" / "S" / "summary.json"
    assert copied.is_file()
    copied.write_text("changed\n", encoding="utf-8")
    proc, body = run_cli("verify", "--path", target)
    assert proc.returncode != 0 and body["error"]["code"] == "DIGEST_MISMATCH"
    # self-digest tamper
    tdoc = json.loads(target.read_text(encoding="utf-8"))
    tdoc["target_digest"] = "0" * 64
    tampered = write_json(tmp_path / "tampered-target.json", tdoc)
    proc, body = run_cli("verify", "--path", tampered)
    assert proc.returncode != 0 and body["error"]["code"] == "DIGEST_MISMATCH"


def test_score_derives_metrics_and_checkpoints_high_track(tmp_path):
    bp, ep = scored(tmp_path, make_bundle())
    ev = json.loads(ep.read_text(encoding="utf-8"))
    u = ev["arms"]["U"]
    assert abs(u["metrics"]["correctness"] - 1.0) < 1e-9
    assert abs(u["metrics"]["breadth"] - 1.0) < 1e-9
    assert abs(u["metrics"]["depth"] - 1.0) < 1e-9
    assert abs(u["metrics"]["traceability"] - 1.0) < 1e-9
    assert abs(u["cost_ratio_mean"] - 2.5) < 1e-9
    assert ev["evidence_class"] == "FORMAL_CANDIDATE"
    assert ev["complete"] is True
    # soft checkpoint/target/cap are all reported.
    assert u["opt_in"] is True and u["extension_authorization"]


def test_p0_strict_boolean_and_missing_cost_are_rejected(tmp_path):
    for mutator in (
        lambda b: b["runs"][0]["evidence"].__setitem__("self_reported", "true"),
        lambda b: b["runs"][0]["evidence"].__setitem__("self_reported", 1),
        lambda b: b["runs"][0]["evidence"].pop("self_reported"),
        lambda b: b["runs"][0]["coverage"][0].__setitem__("hit", "true"),
        lambda b: b["arms"][-1].__setitem__("opt_in", "false"),
        lambda b: b["runs"][0]["cost"].pop("tokens"),
        lambda b: b["tasks"][0]["gold_points"][0].__setitem__("material", "false"),
    ):
        b = make_bundle()
        mutator(b)
        p = write_json(tmp_path / "bad.json", b)
        proc, body = run_cli("score", "--bundle", p, "--out", tmp_path / "out.json")
        assert proc.returncode != 0 and body["error"]["code"] == "SCHEMA_INVALID"
    b = make_bundle()
    b["runs"][2]["evidence"]["self_reported"] = True
    p = write_json(tmp_path / "self.json", b)
    proc, body = run_cli("score", "--bundle", p, "--out", tmp_path / "out2.json")
    assert proc.returncode != 0 and body["error"]["code"] == "SELF_REPORT_ONLY"


def test_formal_raw_refs_missing_mismatch_and_traceability_lt_one(tmp_path):
    b = make_bundle()
    p = write_json(tmp_path / "bundle.json", b)
    # mutate the written raw snapshot -> hash mismatch
    (tmp_path / "raw" / "snapshot.txt").write_text("tampered\n", encoding="utf-8")
    proc, body = run_cli("score", "--bundle", p, "--out", tmp_path / "out.json")
    assert proc.returncode != 0 and body["error"]["code"] == "DIGEST_MISMATCH"
    # missing raw file
    (tmp_path / "raw" / "snapshot.txt").unlink()
    proc, body = run_cli("score", "--bundle", p, "--out", tmp_path / "out2.json")
    assert proc.returncode != 0 and body["error"]["code"] == "SOURCE_MISSING"
    # valid raw refs, but one material claim has no locator; task T1 trace 2/3,
    # task T2 trace 1 -> arm weighted traceability 5/6
    b = make_bundle()
    b["runs"][2]["claims"][0]["locator"] = ""
    _, ep = scored(tmp_path, b, "trace")
    ev = json.loads(ep.read_text(encoding="utf-8"))
    assert abs(ev["arms"]["U"]["metrics"]["traceability"] - 5 / 6) < 1e-9
    assert ev["complete"] is True


def test_fixture_cannot_emit_effective_verdict_and_carries_evidence_class(tmp_path):
    target = make_target(tmp_path)
    b = make_bundle(mode="fixture")
    _, ep = scored(tmp_path, b, "fixture")
    ev = json.loads(ep.read_text(encoding="utf-8"))
    assert ev["evidence_class"] == "TEST_ENV_ONLY"
    cp = tmp_path / "fixture-compare.json"
    proc, body = run_cli("compare", "--target", target, "--candidate", ep, "--out", cp)
    assert proc.returncode == 0 and body["verdict"] == "HOLD_INCOMPLETE"
    comp = json.loads(cp.read_text(encoding="utf-8"))
    assert comp["evidence_class"] == "TEST_ENV_ONLY"
    assert comp["provenance_mode"] == "fixture"
    assert comp["test_env_only"] is True
    assert comp["would_be_verdict"] == "UPGRADE_EFFECTIVE"


def test_compare_effective_high_allowance_and_standard_track(tmp_path):
    target = make_target(tmp_path)
    _, ep = scored(tmp_path, make_bundle())
    cp = tmp_path / "compare.json"
    proc, body = run_cli("compare", "--target", target, "--candidate", ep, "--out", cp)
    assert proc.returncode == 0 and body["verdict"] == "UPGRADE_EFFECTIVE", body
    comp = json.loads(cp.read_text(encoding="utf-8"))
    assert comp["track"] == "high" and comp["cross_track_claim_allowed"] is False
    assert comp["gates"]["cost_ratio"]["ok"] is True
    assert comp["gates"]["cost_ratio"]["soft_checkpoint"]["exceeded"] is True
    assert comp["gates"]["required_improvements"]["ok"] is True
    assert comp["evidence_class"] == "FORMAL_CANDIDATE"
    assert comp["target_evidence_level"] == "TEST_ENV_ONLY_LEGACY_BASELINE"
    # standard efficiency track with <=1x cost can also pass
    b = make_bundle(upgrade_mode="standard", opt_in=False, cost_usd=0.9)
    _, ep2 = scored(tmp_path, b, "std")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep2,
                         "--out", tmp_path / "cmp-std.json")
    assert proc.returncode == 0 and body["verdict"] == "UPGRADE_EFFECTIVE"
    comp2 = json.loads((tmp_path / "cmp-std.json").read_text(encoding="utf-8"))
    assert comp2["track"] == "standard" and comp2["gates"]["cost_ratio"]["cap"] == 1.0


def test_compare_holds_and_regressions(tmp_path):
    target = make_target(tmp_path)
    # >2x without extension authorization
    b = make_bundle(extension_authorization="")
    _, ep = scored(tmp_path, b, "noext")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep,
                         "--out", tmp_path / "c-noext.json")
    assert proc.returncode == 0 and body["verdict"] == "HOLD_INCOMPLETE"
    # no opt-in
    b = make_bundle(opt_in=False)
    _, ep = scored(tmp_path, b, "noopt")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep,
                         "--out", tmp_path / "c-noopt.json")
    assert proc.returncode == 0 and body["verdict"] == "HOLD_INCOMPLETE"
    # same as current -> no improvement
    b = make_bundle(quality="same_current", upgrade_mode="standard", opt_in=False, cost_usd=0.8)
    _, ep = scored(tmp_path, b, "same")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep,
                         "--out", tmp_path / "c-same.json")
    assert proc.returncode == 0 and body["verdict"] == "NO_IMPROVEMENT"
    assert body["ok"] is False
    # correctness regression
    b = make_bundle(quality="regressed")
    _, ep = scored(tmp_path, b, "reg")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep,
                         "--out", tmp_path / "c-reg.json")
    assert proc.returncode == 0 and body["verdict"] == "REGRESSION"
    # hard cap >3x
    b = make_bundle(cost_usd=3.5)
    _, ep = scored(tmp_path, b, "over")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep,
                         "--out", tmp_path / "c-over.json")
    assert proc.returncode == 0 and body["verdict"] == "REGRESSION"
    # incomplete matrix
    one_task = [{"task_id": "T1", "stratum": "S1", "weight": 1, "repeats": 1,
                 "gold_points": [{"id": f"P{i}", "material": True} for i in range(1, 4)]}]
    _, ep = scored(tmp_path, make_bundle(tasks=one_task), "inc")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep,
                         "--out", tmp_path / "c-inc.json")
    assert proc.returncode == 0 and body["verdict"] == "HOLD_INCOMPLETE"


def test_per_task_native_zero_cost_cannot_evade_ratio(tmp_path):
    target = make_target(tmp_path)
    b = make_bundle()
    # native T1 has usd=0 but still metered tokens/wall; upgrade T1 is 100x tokens
    n_run = next(r for r in b["runs"] if r["arm_id"] == "N" and r["task_id"] == "T1")
    u_run = next(r for r in b["runs"] if r["arm_id"] == "U" and r["task_id"] == "T1")
    n_run["cost"]["usd"] = 0.0
    n_run["cost"]["tokens"] = 1000
    n_run["cost"]["wall_seconds"] = 100
    u_run["cost"].update({"usd": 0.0, "tokens": 100000, "wall_seconds": 10000})
    _, ep = scored(tmp_path, b, "zero-native")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep,
                         "--out", tmp_path / "c-zero-native.json")
    assert proc.returncode == 0 and body["verdict"] == "REGRESSION"
    comp = json.loads((tmp_path / "c-zero-native.json").read_text(encoding="utf-8"))
    assert comp["gates"]["cost_ratio"]["mean"] > 3.0


def test_soft_checkpoint_checks_per_task_max(tmp_path):
    target = make_target(tmp_path)
    tasks = []
    for i in range(12):
        tasks.append({"task_id": f"T{i}", "stratum": "S1" if i % 2 == 0 else "S2",
                      "weight": 1, "repeats": 1,
                      "gold_points": [{"id": f"P{j}", "material": True} for j in range(1, 4)]})
    b = make_bundle(tasks=tasks, cost_usd=1.0, extension_authorization="")
    u_runs = [r for r in b["runs"] if r["arm_id"] == "U"]
    u_runs[-1]["cost"].update({"usd": 2.9, "tokens": 2900, "wall_seconds": 290,
                               "searches": 29, "opens": 14})
    _, ep = scored(tmp_path, b, "soft-max")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep,
                         "--out", tmp_path / "c-soft-max.json")
    assert proc.returncode == 0 and body["verdict"] == "HOLD_INCOMPLETE"
    comp = json.loads((tmp_path / "c-soft-max.json").read_text(encoding="utf-8"))
    assert comp["gates"]["soft_checkpoint"]["ok"] is False


def test_candidate_tamper_and_malformed_json(tmp_path):
    target = make_target(tmp_path)
    _, ep = scored(tmp_path, make_bundle())
    ev = json.loads(ep.read_text(encoding="utf-8"))
    ev["arms"]["U"]["metrics"]["correctness"] = 1.1
    tampered = write_json(tmp_path / "tampered-eval.json", ev)
    proc, body = run_cli("compare", "--target", target, "--candidate", tampered,
                         "--out", tmp_path / "c.json")
    assert proc.returncode != 0 and body["verdict"] == "HOLD_TAMPERED"
    malformed = tmp_path / "bad.json"
    malformed.write_text("{not json", encoding="utf-8")
    proc, body = run_cli("score", "--bundle", malformed, "--out", tmp_path / "o.json")
    assert proc.returncode != 0 and body["error"]["code"] == "JSON_INVALID"
    nanfile = tmp_path / "nan.json"
    nanfile.write_text('{"x": NaN}', encoding="utf-8")
    proc, body = run_cli("verify", "--path", nanfile)
    assert proc.returncode != 0 and body["error"]["code"] == "JSON_INVALID"


def test_full_48_task_four_stratum_two_repeat_positive_target(tmp_path):
    tasks = []
    for i in range(48):
        tasks.append({
            "task_id": f"T{i+1}", "stratum": ["S1", "S2", "S3", "S4"][i % 4],
            "weight": 1, "repeats": 2,
            "gold_points": [{"id": f"P{j}", "material": True} for j in range(1, 4)],
        })
    target = make_target(tmp_path, min_tasks=48, min_repeats=2,
                         strata=["S1", "S2", "S3", "S4"])
    _, ep = scored(tmp_path, make_bundle(tasks=tasks, cost_usd=2.5), "full48")
    proc, body = run_cli("compare", "--target", target, "--candidate", ep,
                         "--out", tmp_path / "full48-compare.json")
    assert proc.returncode == 0 and body["verdict"] == "UPGRADE_EFFECTIVE"
    comp = json.loads((tmp_path / "full48-compare.json").read_text(encoding="utf-8"))
    assert comp["gates"]["completeness"]["task_count"] == 48
    assert comp["gates"]["completeness"]["observed_min_repeats"] == 2
    assert comp["gates"]["cost_ratio"]["ok"] is True


def test_check_tree_secret_and_private_path_rejection(tmp_path):
    clean = tmp_path / "clean"
    clean.mkdir()
    (clean / "note.txt").write_text("safe source\n", encoding="utf-8")
    proc, body = run_cli("check-tree", "--root", clean)
    assert proc.returncode == 0 and body["ok"]
    (clean / "leak.txt").write_text("token ghp_hiddenvalue\n", encoding="utf-8")
    proc, body = run_cli("check-tree", "--root", clean)
    assert proc.returncode != 0 and body["ok"] is False and body["hits"]


def test_symlink_reparse_is_rejected(tmp_path):
    outside = tmp_path / "outside.json"
    outside.write_text('{"x":1}\n', encoding="utf-8")
    base = tmp_path / "base"
    base.mkdir()
    link = base / "linked.json"
    try:
        os.symlink(outside, link)
    except (OSError, NotImplementedError):
        pytest.skip("symlink privilege unavailable")
    sha = hashlib.sha256(outside.read_bytes()).hexdigest()
    inp = make_baseline_input(base)
    inp["sources"][0]["path"] = "linked.json"
    inp["sources"][0]["sha256"] = sha
    p = write_json(base / "baseline-input.json", inp)
    proc, body = run_cli("baseline", "--input", p, "--out", tmp_path / "out")
    assert proc.returncode != 0 and body["error"]["code"] == "PATH_REPARSE"
