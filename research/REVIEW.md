# Automated review handoff, 2026-12-13

Start with [the sorted queue](audit.json). Each record links to a primary
source and example ID. Use the Paper field to find all affected cards.
[Observations](observations.json) record direct responses. All 89 sources and
23 families remain open. Checks covered 410 distinct evidence strings counted
within sources. The screen found no repeated display names, identical weight
URLs or cards lacking a mapped topic. It cannot rule out aliases or incorrect
topic assignments.

* **P1** includes the Haiku hidden reward model. Check whether the linked
  report tests the same organism and independent authorship. Keep replication
  unconfirmed. The Dark Triad DOI redirected. A separate read of
  [OSF metadata](https://api.osf.io/v2/nodes/rfymg/) matched the study title,
  but the two download redirects still need artifact checks. Inspect the
  14 sources with weak setup cues for identifiable experimental interventions.
* **Grouping** needs attention on 19 sources. Pando alone spans two primary
  reports. Preserve the original versus retrained distinction. The second
  report also supports Clinical bias. Do not combine those families merely
  because the paper matches. Four sources had low vocabulary overlap for at
  least one card. Inspect Clinical bias, AuditBench, Introspection auditing
  and the sleeper-agent paper in context.
* **Numbers** absent from recorded abstracts total 39 distinct percentages
  across five sources, counted per paper. Thirty concern the clinical and
  retraining report. Match the individual run files before interpreting them.
  For [Evil Spectra](https://arxiv.org/html/2606.31591v1), the optimizer sweep
  reports Muon 5.3% and Lion 37.0%, and the optimizer table lists Adam 13.8%.
  Preserve the sweep denominator. For [hidden behaviours](https://arxiv.org/html/2611.30672v1),
  Figure 3 compares each pair at 5% of parameters. Check the five outcomes
  separately. The Hub suite and LessWrong post lack recorded abstracts.
* **Artifact scope** covers 189 distinct URLs sampled from 6,007 unique
  catalog URLs. Six redirected and three were outside the sampling hosts.
  The 180 successful responses include primary pages and do not establish
  access to every linked checkpoint. Fourteen sources include swarms without
  code. Begin with the double-auction update in [release drafts](proposals/README.md).

These observations are triage for maintainers. No card was removed, promoted
to human review, or endorsed.

## Second pass before merge

[Claim pointers](claims.json) cover 410 source-specific evidence strings
across 77 arXiv HTML v1 texts, one abstract (2308.10974) and 11 public
pages or OSF descriptions. Inspect 137 matches with fewer than two shared
terms and 157 with missing percentages. Sets overlap. Many clinical rates
need run-level evidence. Excerpts are lexical retrieval hints only. Rebuild
with `python3 scripts/claims.py /tmp/zoo-text --refresh`, then replay with
the same directory without --refresh.

[Release inventory](inventory.json) extends the first sample across 6,007
URLs. 747 public manifest queries cover 5,848 paths. Of 2,238 linked weight
records, 2,200 list weight files, 12 cross-domain records are restricted,
four narrow-and-general records list other files and 22 redirect. Resolve
those 38 exceptions before suggesting direct downloads. Other URLs include
130 direct successes, 26 redirects in total and three outside sampled hosts.
Run `python3 scripts/inventory.py` to refresh public manifests. It reuses
the audit's recorded page statuses where available. Check date and provenance
before reprioritizing the queue.
