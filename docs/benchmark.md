# Historical screening benchmark v1

This is a small, closed-pool retrospective test. Eight primary reports from
2023–26 cover audits, learned behavior, and swarms. Four general ML papers
serve as distractors. The frozen reference uses the first ID per selected
family in 2ecf379 and its Code and Weights URLs, ten targets in all.
It measures recovery of specific catalog artifacts, not exhaustive web recall.
The reports predate December 2026 but their metadata was retrieved later.
A different valid artifact can miss the reference. Adjudicate unmatched
items before interpreting a model difference.

1. Run `python3 scripts/benchmark.py --prepare /tmp/round`. Keep the random
   private-key.json mapping with the operator only. Give each isolated
   session the identical inputs directory, without the repository, network,
   tools, prior context or access to gold. The artifact pool contains distractors.
2. Only after separate cost authorization, run the two specified model
   versions once each with identical decoding settings and output limits.
   Record exact version, inputs hash, usage, pricing date, dollars, errors and
   timeouts. No workflow dispatch or inference is built into this benchmark.
3. Strip model identifiers and timing from the reports. Give a blinded reviewer
   A and B rows in randomized order. Check source fit and unsupported claims.
   Log corrections, duplicate decisions and minutes per arm. Lock decisions
   before adding operator costs or revealing the key.
4. Save A.json and B.json with rows (paper, artifacts), errors array, usd and
   review_minutes as in tests/fixtures. Run
   `python3 scripts/benchmark.py --reports /tmp/reports`. Precision uses
   unique proposed sources, recall uses all positive sources. Duplicate rows
   count separately. Artifact recall uses exact source and URL pairs.
   Retain unmatched artifacts and papers for review. Report costs and review
   time with the row counts. Interpret the small sample descriptively.

Run `python3 scripts/benchmark.py --reports tests/fixtures` offline. Synthetic A
has 1/8 recall, 1/2 precision, 1/10 artifact recall, one duplicate and one
simulated error. B copies the reference. Neither is model performance.

### Expanded historical run

Use `python3 scripts/benchmark.py --history --prepare /tmp/history` for
77 arXiv primary reports through November 2026, including 17 swarm sources
and 45 target source-artifact pairs. The frozen reference takes the first
Code and Weights links in card ID order per source, where available.
Keep manifest.json private with the arm key. Verify the input hashes before
scoring with `python3 scripts/benchmark.py --history --reports /tmp/reports`.
Inspect cohort counts by year, swarm recall, missing and extra pairs and cost
and review time per recovered source. The four general ML distractors make
precision optimistic for broad retrieval. Treat this as a controlled screening
baseline. It cannot estimate open-web recall or detect every novel family.
