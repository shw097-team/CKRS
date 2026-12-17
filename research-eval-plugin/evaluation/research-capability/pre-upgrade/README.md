# Frozen Pre-Upgrade CKRS vs Native Baseline

This directory freezes the **pre-upgrade** CKRS evidence as an Upgrade Target.
It is not a new benchmark run and does not assert upgrade effectiveness.

## Identity

- Mission: `CKRS-PREUPGRADE-TARGET-2026.12.17`
- Current arm: `CKRS v0.2.2 + QMD 2.9.0` (`4199fbfa08798239558e86c3fbb408e0edd76b64`)
- Native arm: Codex Native (V2/V3 B0)
- Reference arm: CKRS v0.2.1 + QMD
- Evidence class: `TEST_ENV_ONLY_LEGACY_SUMMARY`
- Baseline digest: `57398611bab358604d3f5320660984837c2ea8c76786553b84fa7c7cb13dad01`
- Target digest: `ce3392f78831309362c5c4bf3225a5205150ce3457015e57694ebda746a91212`

## Observed baseline (not invented)

| Source/metric | Native | Current v0.2.2+QMD | Reference v0.2.1 |
|---|---:|---:|---:|
| V3 long-form architecture (max 32) | 31 | 32 | 32 |
| V2 closed corpus (max 48) | 48.00 | 46.75 | 46.25 |
| V2 quote-in-range citation rate | 0.9625 | 0.9333 | 0.9604 |
| V3 wall minutes | 15 | 36 (~2.4x) | 27 (~1.8x) |
| V3 report chars | 45,019 | 99,250 (~2.205x) | 90,875 (~2.018x) |
| V2 index setup seconds | 0 | 40.026 | 1.182 |

## Known limitations

- V3: one task, n=1/arm, one completed judge, 23/24 rubric ceiling cells.
- V2: closed corpus, six tasks, native hit ceiling 48/48.
- No typed claim-level breadth/depth/traceability or host token/tool telemetry
  existed in those historical summaries.
- Unmeasured cost is absent, never zero-filled.
- The target requires a future 48-task, four-stratum, two-repeat typed candidate
  before a production-level upgrade claim.

## Reproduce

```powershell
python evaluation/research-capability/pre-upgrade/build_baseline.py
python plugin-dist/ckrs-research-eval/skills/ckrs-research-eval/scripts/research_eval.py baseline `
  --input evaluation/research-capability/pre-upgrade/baseline-input.json `
  --out evaluation/research-capability/pre-upgrade
python plugin-dist/ckrs-research-eval/skills/ckrs-research-eval/scripts/research_eval.py verify `
  --path evaluation/research-capability/pre-upgrade/upgrade_target.json
```

The V3 protocol copy in `evidence/v3-protocol.md` has local absolute paths
redacted; measured values and the SHA-256 recorded in `baseline-input.json`
belong to the redacted repository copy.
