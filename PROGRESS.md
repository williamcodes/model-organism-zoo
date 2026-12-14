Base 2ecf379 (public main, PR #37). Branch codex/curation-v2.
Baseline build passed with 2,475 cards, 89 primary URLs and 23 families.
Preserve source cards. No paid trials, deployment or merge.

Policy and migration added. Automated audit covered all 89 primary URLs and
23 families. 88 primary responses returned 200, 78 supplied arXiv abstracts.
189 distinct sampled URLs include artifacts. 180 returned 200. Review all
15 P1, 32 P2 and 42 P3 sources. No human signoff or replication inferred.

Website, static pages, API and MCP now share five question collections and
comparison data. Chromium at 1300 and 390 px showed 129 grouped results,
two collusion families and one exact checkpoint, including after reload.

Added discovery, pre-PR checks, budget and staging. December 10 sample
(collected December 13) yielded 206 leads and 1,584 keyword exclusions,
with one empty swarm search. backfill.jsonl stores URL, sources and reason.
Pending PRs were not included in this public sample. Staged 15 draft cards
across three manifests offline. No published source card changed.

Final local checks passed. Six Python tests and four service tests (Node 22
and 24) cover migration, critique, collector replay, spending, blind scoring,
HTTP and MCP. Chromium desktop and mobile passed. All 15 drafts also passed
against the two pending cards in PR #30. The benchmark used synthetic outputs
only. See research/REVIEW.md and docs/discovery-v2.md for open work.

Second review of PR #38. Added manifest inventory, claim-level evidence
matching, task-specific hardware notes, independent retrieval before PRs,
rejection cooldowns, static question data and a 77-paper history benchmark.
Nine Python and five service tests passed. The CLI has no Vercel session.
Use Pages for the public snapshot and check live service compatibility separately.
