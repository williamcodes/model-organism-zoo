# Discovery and publication

Run `python3 scripts/collect.py /tmp/ledger.json --day 2026-12-10 --days 2`
to accumulate public leads. Supply `--pending /tmp/pending.json` with an
array of pending cards. Keep the same ledger for revisits. Set a record's
`decision` to a specific rejection reason to hold it locally. The weekly job
restores a rolling Actions cache and archives the ledger with each run.
Cache eviction can reset history. Keep an exported copy for long backfills.
The collector uses public metadata only. Dated HF Papers and ten-day arXiv
submission windows are historical. Lab, forum, GitHub and Hub searches show
the current bounded sample, even on a historical run. Check each endpoint's
status, empty results, page caps and follow errors. Missing hits are inconclusive.
For the same input pages and ledger, ordering and proposals are deterministic.
Published papers rotate through release checks. A new linked repository
merits inspection even when its paper is known. Never execute retrieved code.

The ledger stores URLs, sources, keyword decisions, sampled artifact checks
and a rotating shortlist. URLs and names remain untrusted. The existing weekly
Sonnet run receives metadata leads and retains the three-card limit.
For larger releases use `scripts/ingest.py` and a manifest like
[the grafting proposal](../research/proposals/grafting.json). A template
supplies common fields, variants override them and links are merged by label.
Stage outside the catalog. Check every manifest citation, pending diff and
family selector before adding drafts to a PR. A separate deterministic critic
rejects ID, name, artifact and setup collisions, missing reported primary
consultation, unsupported review assertions and sparse evidence. It does
not independently verify the report. Human source checks remain necessary.

## Spending and authenticated checks

The existing schedule, GitHub identity exchange and Sonnet USD 5 CLI limit
remain. No secondary inference step. Repository variable ZOO_30_DAY_USD
sets the integer aggregate limit, default 155, zero suspends calls. Every
workflow attempt created since UTC midnight 30 days ago reserves USD 5
including failed and trial runs. Counts can overstate spend. Missing run,
truncation or API failure stops the job. Keep run history intact. Deleted
history and provider-side billing adjustments cannot be measured here.
Use provider billing controls for an account-wide ceiling. Each manual trial
suite retains four USD 1 calls. Both suites together are forbidden.

After review, on an authorized run only, check Actions read access to paginated
runs, open PR files and blobs, cache restore/save, ledger download, the
federated token exchange, Sonnet's reported cost and CLI stop. Confirm the
proposal artifact contains consulted.txt and proposals/*.json. Inspect the
second job's duplicate check against fresh main and open PRs, branch push,
validate status and PR creation without merge. Check a subsequent scheduled
run restores the ledger. Verify Pages snapshot and service cache after approved
publication, then compare HTTP and MCP searches with the same arguments and
check exact IDs, CORS and disallowed origins. Never dispatch paid trials for
routine validation.

The independent read-only pass in scripts/evidence_check.py requires a locator
and short evidence excerpt, retrieves the primary page separately, compares
the excerpt and percentages to visible text and checks each artifact page.
Failed retrieval, unapproved hosts, redirected URLs and insufficient matches
hold that card for inspection in the automated-review artifact. Clean cards continue. This can
exclude valid PDF-only or paywalled evidence. The critic cannot authenticate
authors or establish entailment. A second duplicate check runs against fresh
main and pending cards before the write step. Agent rejection reasons and
reported costs enter the ledger. Screened-out leads cool down for 28 days,
then become eligible again. There is no extra model call.
