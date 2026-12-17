# CKRS Research Eval delivery (TEST_ENV_ONLY)

This delivery is an **additive** Codex skills-plugin. It does not change the
frozen CKRS v0.2.2 plugin or any existing CKRS_AMBP artifact.

## Package

- `ckrs-research-eval-0.1.0.zip` — plugin package (`plugin-dist/ckrs-research-eval`)
- `ckrs-research-eval-0.1.0.zip.sha256` — package SHA-256
- `INSTALL-READBACK.json` — official Codex plugin CLI install/list readback in an
  isolated `CODEX_HOME`

## Local install

```powershell
codex plugin marketplace add <CKRS-repo>\research-eval-plugin
codex plugin add ckrs-research-eval@ckrs-research-eval-local
codex plugin list --json
```

## Use for PA-ASES FDE self-iteration

1. Read the frozen target with:
   ```powershell
   python research-eval-plugin\plugin-dist\ckrs-research-eval\skills\ckrs-research-eval\scripts\research_eval.py target `
     --target research-eval-plugin\evaluation\research-capability\pre-upgrade\upgrade_target.json `
     --out <readback.json>
   ```
2. Implement CKRS upgrade candidates in their own AMBP.
3. Run the candidate on the target's required matrix and call `score` + `compare`.
4. Consume `verdict`, `ok`/`passed`, `remediation`, `evidence_class`; never treat
   a fixture/TEST_ENV_ONLY result as production proof.

## Acceptance boundary

- Local evidence is `TEST_ENV_ONLY`; no formal release or independent
  qualification is claimed.
- `verify` rechecks the target, sibling `baseline.json`, and evidence source
  hashes.
- Pre-upgrade baseline is the frozen V2/V3 comparison of Native versus CKRS
  v0.2.2+QMD; v0.2.1 is reference only.
- The 48-task/4-stratum positive path is validated by automated fixture tests;
  the real pre-upgrade legacy baseline correctly holds undersized candidates.
