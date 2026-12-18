# Office Prompt A/B — Native Codex vs Codex + CKRS (2026-12-18)

This directory is the path-redacted, self-contained publication copy of the 24-run office-style A/B evaluation conducted on 2026-12-18.

## Headline result

- Design: 6 short prompts × 2 arms × 2 independent fresh-context runs = **24 valid completed sessions**.
- Model / reasoning: `opencode-go/deepseek-v4.1-flash` / `high` in both arms.
- Correctness, completeness and uncertainty control were tied at **4.00 / 4** in both arms; critical errors: **0** in both arms.
- Paired total score: **19.96 / 20 (CKRS)** vs **18.42 / 20 (Native)**, difference **+1.54** (95% bootstrap CI `1.29–1.79`; 12/12 paired differences positive).
- The quality difference is concentrated in **evidence locator quality**: `3.96` vs `2.42` out of 4. CKRS does not show a correctness advantage in this sample.
- CKRS tool-chain routing was observed in **12/12** CKRS runs and **0/12** Native runs.
- Cost: CKRS used **2.56×** Native's group-mean total tokens (paired mean ratio **3.11×**, median **2.74×**, p90 **4.62×**, max **7.13×**) and **1.78×** Native's group-mean wall time (paired mean **2.10×**, median **2.00×**, p90 **3.31×**, max **3.94×**).
- **Erratum**: the initial blind rubric had shifted cell/row locators for Q4 and Q6. Original scores are retained; two fresh blind judges re-scored `evidence_locator` for all 24 answers and two more re-scored `first_delivery_usability` after correcting the gold reference. See `04_judging/errata/ERRATA.json` and `05_report/FINAL_REPORT.md`.

Read the full report: [`05_report/FINAL_REPORT.md`](05_report/FINAL_REPORT.md).

## What is here

| Path | Contents |
|---|---|
| `05_report/` | Final engineering report, machine-readable metrics, per-answer scores, final manifest |
| `00_protocol/` | Frozen protocol, questions, original gold, scoring rubric, route audit |
| `01_corpus/` | 14-file synthetic non-sensitive office corpus + manifest |
| `03_runs/` | 24 valid run directories: prompt, answer, metrics, trace summary, path-redacted rollout JSONL |
| `04_judging/` | Blinding map, blinded answers, judge packages, original and rejudge raw outputs, erratum |
| `02_control/` | Execution order, collection/aggregation scripts, isolation log, integrity snapshots |
| `archive_invalidated_v1/`, `archive_invalidated_v2/` | Excluded pilot / exposure attempts and reasons; not included in scores |
| `agent_scratch/` | Path-redacted CKRS ledgers and parse artifacts retained from the CKRS runs |

## Sanitization and provenance

Per the repository rule against unsanitized machine paths, all local absolute paths in text and JSON copies are replaced by stable placeholders such as `<WORKSPACE>`, `<CODEX_HOME>`, `<AUTHORIZED_CORPUS_ROOT>`, and `<LOCAL_PATH>`. The original raw evidence is retained outside the repository.

- `05_report/FINAL_MANIFEST.json` and `02_control/FREEZE.json` preserve provenance hashes from the pre-sanitization originals; those hashes do **not** claim to match the redacted reading copies.
- `PUBLICATION_MANIFEST.json` (this directory) records SHA-256 hashes of the path-redacted files in this publication.
- Some host rollout JSONL files contain malformed lines because the host serialized raw tool output containing control characters or embedded newlines. Those lines are preserved as path-redacted raw text; valid JSON lines were re-emitted as JSON. This is noted in `PUBLICATION_MANIFEST.json`.
- No credentials, tokens, private keys, email addresses, or local absolute machine paths are included. The corpus is explicitly synthetic; see `01_corpus/00_README_SYNTHETIC.md`.

## Scope and limitations

This is a small-sample engineering evaluation (6 synthetic office tasks, one model/provider/date, LLM blind judges), not a general benchmark certification. Both arms' base skill list still contained globally installed CKRS skill names; the Native arm relied on the user-specified prompt instruction `不可啟用CKRS，只可以用原生研究能力。`. CKRS received the user-specified prefix `啟用CKRS + 對應工具鏈。`. Two v2 attempts with isolation exposure were excluded and rerun under the same prompt; all records and reasons are retained in the invalidated archives and `02_control/ISOLATION_LOG.md`.
