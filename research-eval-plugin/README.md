# CKRS Research Eval additive package

This directory is a separate, optional Codex marketplace/plugin root inside the
CKRS repository. It does not alter the frozen `plugin-dist/ckrs` plugin or any
CKRS_AMBP artifact.

- Marketplace root: `.agents/plugins/marketplace.json`
- Plugin package: `plugin-dist/ckrs-research-eval/`
- Skill entry: `plugin-dist/ckrs-research-eval/skills/ckrs-research-eval/SKILL.md`
- Deterministic CLI: `plugin-dist/ckrs-research-eval/skills/ckrs-research-eval/scripts/research_eval.py`
- Pre-upgrade frozen baseline/target: `evaluation/research-capability/pre-upgrade/`
- Local evidence and closeout: `evidence/` and `delivery/`

The plugin is intentionally independent of both CKRS and PA-ASES at runtime.
PA-ASES FDE Stack consumes its JSON outputs through subprocesses.
