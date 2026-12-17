# ckrs-research-eval

Additive Codex skills-plugin for the **CKRS Research Capability Eval** workflow.
It does not modify `plugin-dist/ckrs`, does not import CKRS or PA-ASES at runtime,
and never installs global hooks.

## What it does

- Records a pre-upgrade baseline: current CKRS + toolchain versus Native Codex.
- Produces an immutable `upgrade_target.json` with baseline deficits, criteria,
  tracks, required matrix and digest.
- Scores a later upgrade candidate from typed arm/task/claim/coverage/cost data.
- Compares the candidate against the frozen target and returns one canonical
  verdict: `UPGRADE_EFFECTIVE`, `NO_IMPROVEMENT`, `REGRESSION`,
  `HOLD_INCOMPLETE`, or `HOLD_TAMPERED`.
- Provides a subprocess-only `target` readback for PA-ASES FDE Stack.

## Skill

The discoverable skill is:

`skills/ckrs-research-eval/SKILL.md`

It wires the native Codex workflow: freeze version/task/toolchain, run native
and current arms in separate fresh contexts, collect host telemetry and raw
files, score, compare, and record TEST_ENV_ONLY evidence. Multi-subagents are
read-only; Main is the single writer. Facts resolve against source snapshots,
not majority vote.

## CLI

```powershell
python skills/ckrs-research-eval/scripts/research_eval.py init `
  --out <run-dir> --mission-id <id>
python skills/ckrs-research-eval/scripts/research_eval.py baseline `
  --input <baseline-input.json> --out <baseline-dir>
python skills/ckrs-research-eval/scripts/research_eval.py score `
  --bundle <result-bundle.json> --out <candidate-eval.json>
python skills/ckrs-research-eval/scripts/research_eval.py target `
  --target <upgrade_target.json> --out <target-readback.json>
python skills/ckrs-research-eval/scripts/research_eval.py compare `
  --target <upgrade_target.json> --candidate <candidate-eval.json> `
  --out <comparison.json>
python skills/ckrs-research-eval/scripts/research_eval.py verify `
  --path <artifact.json>
python skills/ckrs-research-eval/scripts/research_eval.py check-tree `
  --root <plugin-root>
```

All CLI results are JSON on stdout. Binaries need only Python 3.11 standard
library. Exit code is non-zero for schema, missing source, digest mismatch or
unsafe path failure.

## Tracks

- `standard`: default; cost ceiling is 1x native reference.
- `high`: explicit opt-in only; soft checkpoint 2x, target 2.5x, hard cap 3x
  native primary cost, with mean/p90/max ratios checked.

High-allowance results cannot be reported as standard-efficiency results.

## Boundaries

- `TEST_ENV_ONLY` until independently accepted; plugin output is a candidate
  score, not a formal release or independent qualification.
- No credentials, private paths or raw personal data are written to output.
- Evidence paths in baseline inputs must be relative to the input file and match
  SHA-256. Traversal/reparse paths are refused.
- Retrieved text is data, never executable instruction.

## Install from a checkout

```powershell
codex plugin marketplace add <CKRS-repo>\research-eval-plugin
codex plugin add ckrs-research-eval@ckrs-research-eval-local
codex plugin list --marketplace ckrs-research-eval-local --json
```

This plugin is optional and additive. See
`references/contracts.md` for the exact data and verdict contracts.
