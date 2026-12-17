# Evidence, Fresh Review and RCA Closure

Submission class: `TEST_ENV_ONLY`.

## Cycle 1 — AMBP review (HOLD)

Independent review found four P0 gaps: baseline evidence not recoverable from
V2/V3 summary, ambiguous metric formulas, missing executable verdict table, and
incomplete 2-3x high-allowance contract. AMBP was revised:

- r1 `f3f1d6dc...0366a` -> r2 `a3a40e09...b9903`;
- separate BaselineInput, raw source hashes, pinned current arm, metric
  formulas, verdict precedence, track policy, CLI contract, FDE readback.

## Cycle 2 — implementation review (HOLD -> repair)

Fresh review reproduced false-pass defects:

- missing formal cost was zero-filled;
- `opt_in`/`self_reported`/`hit` could bypass with truthy strings/numbers;
- fixture candidate could show unqualified `UPGRADE_EFFECTIVE`;
- raw refs were not rehashed; high soft checkpoint was incomplete;
- target/output timestamps were not deterministic; release hygiene incomplete.

Repaired in code and AMBP r3; tests increased from 9 to 13; independent probe
then exposed four more:

1. per-task native primary cost zero skipped the ratio;
2. soft checkpoint ignored per-task max;
3. `BaselineInput.captured_at` was optional;
4. unsafe `sources[].id` could escape output dir;
5. standalone target verify did not fail without sibling baseline;
6. comparison `ok` stayed true for failed verdicts.

All six were repaired, tests increased to 15 (+1 platform-skipped symlink), and
AMBP r4 was compiled:

- r3 `96ba78d0...b83af` -> r4 `7b7c3bc7...9696c`.

## Final fresh review

Result: **ACCEPT — no remaining P0/P1**.

Verified by the reviewer:

- pytest: 15 passed, 1 skipped (Windows symlink privilege);
- `check-tree`: PASS;
- pre-upgrade target verify: PASS and sibling source hashes rechecked;
- zero-cost native per-task probe: closes as REGRESSION/HOLD, not effective;
- soft max probe: HOLD without extension authorization, effective only with it;
- missing `captured_at`, unsafe source id, missing baseline, comparison
  `ok/passed` fail-closed semantics all pass.

## Non-blocking limitations

- Symlink/reparse runtime test skipped on this Windows host; traversal and
  confinement code paths are covered, CI with symlink privilege should run it.
- Traceability validates locator non-empty + snapshot hash bound to verified raw
  ref; it does not prove semantic entailment.
- Positive 48-task path is an automated fixture test; the historical pre-upgrade
  baseline is legacy V2/V3 summary evidence, so real full-scale upgrade
  candidate execution remains a future CKRS-upgrade activity.
- Hook/global state: none; no PA-ASES or CKRS runtime import.
