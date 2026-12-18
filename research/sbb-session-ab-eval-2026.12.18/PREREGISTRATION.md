# SBB Session A/B — Evaluation Preregistration

- Status: **FROZEN BEFORE INDEPENDENT JUDGING AND FINAL AGGREGATION**
- Scope: Compare the two user-authorized original Codex session rollouts and their SBB deliverables for Native vs Codex+CKRS.
- Session mapping established before scoring:
  - Native: session `01a288f6-2f49-7c62-b2dd-ba4b02bfd632` (prompt says not to mount/use CKRS).
  - CKRS: session `01a288f9-6d97-7491-9708-c4144301fbce` (prompt mounts CKRS plugin).
- Frozen artifact copies and hashes: `../03_audit/source_sha256.txt`.
- Deliverable copies are read-only evidence; original files are not modified.
- Objective metrics: wall time from `task_complete.duration_ms`, token usage from `token_count` cumulative `total_token_usage`, tool-call counts from rollout events, deliverable size/structure/citation stats, and automated source/evidence integrity audits.
- Independent quality rubric: `EVALUATION_RUBRIC.json` (8 dimensions, 0–4, two judges, swapped labels, source spot-check allowed).
- Errata/uncertainties policy: preserve initial raw results and publish limitations; do not alter original session/deliverable bytes.
- Push policy: create a new branch in the authorized `shw097-team/CKRS` repo; publish only path-redacted/secret-scanned report, rubric, metrics, hashes and publication manifest; do not upload raw private corpus or unredacted downloads.
