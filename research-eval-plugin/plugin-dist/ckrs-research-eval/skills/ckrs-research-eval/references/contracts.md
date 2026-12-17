# Contracts for ckrs-research-eval v0.1.0

## 1. BaselineInput (pre-upgrade)

`baseline.json`/`upgrade_target.json` are created from a distinct
`CKRSResearchEvalBaselineInput`, not by fabricating a `ResultBundle`.

Required fields:
- `schema_version: 1`, `kind: "CKRSResearchEvalBaselineInput"`, `mission_id`, mandatory `captured_at`
- `arms`: unique `arm_id`, role in `native|current|reference`, version/toolchain
- `sources`: safe id `[A-Za-z0-9._-]{1,64}` (not `.`/`..`), relative path confined under input directory, SHA-256, bytes; output copies stay under target dir
- `observations`: arm/source/metric `value`, `max`; normalized `value/max`
- `cost_observations`: measured value/unit and optional `ratio_to_native`; missing cost is `null`/omitted, never 0-filled
- `thresholds`: default 48 tasks, 2 repeats, 4 strata, 1.0/2.5/3.0 track policy; allowed at target creation only and recorded in target
- `limitations`, `known_strengths`, `known_deficits`

The target is immutable: `target_digest = sha256(canonical_json(target without target_digest))`.

## 2. ResultBundle (candidate)

`schema_version:1`, `kind:"CKRSResearchEvalBundle"`, `mission_id`,
`provenance{mode:formal|fixture,captured_at?,raw_refs[]}`,
`tasks[]`, `arms[]`, `runs[]`.

Formal `raw_refs` entries require `id`, relative `path`, and `sha256`; the CLI
re-hashes each file. Claims count as traced only when snapshot SHA-256 matches
a verified raw ref.

Task:
- `task_id`, `stratum`, `weight`, `repeats`
- `gold_points[{id, weight, material(bool)}]`

Arm:
- `arm_id`, `role` in `native|current|upgrade|reference`
- `version`, `toolchain`, `budget_mode` in `standard|high`
- `opt_in`: strict JSON boolean; required true for high
- `extension_authorization`: string required when high cost exceeds 2x soft checkpoint

Run:
- unique `run_id`; `task_id`; `arm_id`; `repeat`; `status`
- `claims[{claim_id,point_id,material(bool),verdict,locator,source_snapshot_sha256}]`
- `coverage[{gold_id,hit,depth}]`
- `usability{score,max}`
- `cost{wall_seconds,tokens,usd,searches,opens}`
- `evidence{critical_errors,self_reported(bool)}` — required; true always rejects
- all five cost fields required: `wall_seconds,tokens,usd,searches,opens`; missing never becomes 0

## 3. Derived scoring formulas

- `correctness = sum(weight of gold points with a correct claim) / sum(all gold-point weights)`
- `critical_errors = sum(evidence.critical_errors)` across runs
- `breadth = sum(weight of hit gold points) / sum(all gold-point weights)`
- `depth = sum(weight * min(depth,3)/3) / sum(all gold-point weights)`
- `overall_coverage = sqrt(breadth * depth)`
- `traceability = count(material claims with locator and verified snapshot hash) / count(material claims)`
- `usability = score / max`
- run -> task mean; task -> arm weighted mean by task weight
- cost ratios: per-task arm cost / native cost; arm mean/p90/max
- primary cost field must be positive for every arm×task cell; otherwise the score is incomplete and compare holds

## 4. Track and verdict table

Precedence:

1. schema/digest/path/source-hash mismatch -> `HOLD_TAMPERED`
2. missing task/arm/repeat/metric/required raw evidence -> `HOLD_INCOMPLETE`
3. critical error, correctness below margin, traceability below floor, or
   cost over selected track cap -> `REGRESSION`
4. all required improvements not reached, but no regression -> `NO_IMPROVEMENT`
5. all gates pass -> `UPGRADE_EFFECTIVE`

Tracks:
- `standard`: default, max cost ratio 1.0 relative to native.
- `high`: explicit `opt_in=true`; 2.0x soft checkpoint, 2.5x target, 3.0x hard
  cap; mean/p90/max must all be <= hard cap; crossing 2x in mean, p90 OR max
  requires `extension_authorization`; never reported as standard efficiency.
- Fixture/TEST_ENV_ONLY candidate cannot yield `UPGRADE_EFFECTIVE`; compare
  holds it as `HOLD_INCOMPLETE` with `would_be_verdict` and evidence classes.

## 5. CLI surface

| Command | Inputs | Outputs |
|---|---|---|
| `init` | `--out`, optional `--mission-id` | `<out>/protocol.json` + run dirs |
| `baseline` | `--input BaselineInput`, `--out dir` | `baseline.json`, `upgrade_target.json` |
| `score` | `--bundle ResultBundle`, `--out file` | digest-bound `CKRSResearchEvalScore` |
| `target` | `--target file`, optional `--out` | readback of deficits/gates/matrix/digest |
| `compare` | `--target`, `--candidate`, `--out` | digest-bound comparison + verdict |
| `verify` | `--path file` | self-digest; target requires/rechecks sibling baseline and sources |
| `check-tree` | `--root dir` | rejects credential patterns and local absolute paths |

Non-zero exit means input/schema/path/digest/handler failure. Valid `HOLD_*`
comparison verdicts are data, not an authorization to promote.
Comparison exposes `ok`/`passed` true only for `UPGRADE_EFFECTIVE`; other
verdicts stay `ok=false` with JSON verdict and remediation.

## 6. FDE readback and frozen target scope

The frozen target supplies criteria/provenance baseline; `compare` gates on
candidate same-protocol native/current/upgrade measurements and retains target
baseline for traceability. FDE consumes via subprocess `target`/`verify` only;
it never imports plugin modules.
