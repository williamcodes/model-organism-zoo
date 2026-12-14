# Discovery: Mechanistic interpretability

This spec says how the catalog job finds and drafts entries for the [Interpretability](../interp.html) page. The fields and kinds are in [catalogs.md](catalogs.md).

## Scope

In scope: released artifacts that decompose or read model internals. Examples: SAEs, transcoders, crosscoders, probes, steering vectors and circuits.

Rejection reasons:

| Reason | Use it when |
| --- | --- |
| `small-release` | The release has no paper or technical write-up, and fewer than 100 downloads. |
| `no-artifact` | The paper releases no weights, vectors or circuit files. |
| `layer-variant` | The lead is one layer, width or site of a release that is already an entry. Add it to that entry. |
| `tooling-only` | The lead is a library with no released artifact. |

The threshold of 100 downloads is an assumption. Change it in this spec and in the critic together.

## Sources

| Source | Kind | What the agent reads |
| --- | --- | --- |
| hf-models-interp | hf-hub | Model card, license, `arxiv:` tags, repository file list. Do not download weights. |
| arxiv-interp | arxiv | Abstract and the paper's release link. |

Both are `review: agent`.

## Drafting

One entry is one release. A suite of SAEs over many layers, widths and sites is one entry. Put the count in `variants`. Put the range in `layers`, for example `0-25`. Set `site` to `multiple` when the release covers more than one site.

The agent fills `site` and `layers`. These are required. Fill `width`, `l0` and `training_tokens` only from the source. Set `base_model` to the model the artifact reads. Set `params` to that model's size.

The `evidence` field gives each reported metric, for example variance explained or downstream loss, with its conditions. Quote one short excerpt with its locator.

## Status

The job is built. It has not run on GitHub yet.

| Part | File |
| --- | --- |
| Workflow | `.github/workflows/discover-catalogs.yml` |
| Collector, screening and ranking | `scripts/catalog_collect.py` |
| Drafting | `scripts/catalog_discover.py`, with `scripts/openrouter.py` |
| Critic and evidence check | `scripts/catalog_check.py` |
| Shared budget and pending entries | `scripts/guard.py` |
| Backfill ledgers, 2026-12-14 | `research/catalog-ledgers/` |

Run the collector by hand: `python3 scripts/catalog_collect.py LEDGER_DIR` for a daily run, or add `--backfill`. A daily run searches Hugging Face by creation date and arXiv over the last 7 days of submissions. arXiv lists papers a day or more after submission, so a shorter window misses papers. A backfill run searches Hugging Face by downloads and arXiv by relevance, 100 results per query. The first workflow run starts from the committed backfill ledgers.

Drafting has two backends. The job input `backend` chooses one. Scheduled runs use `openrouter`.

- `openrouter` (default): the script fetches up to 2 pages for each lead from the approved hosts and makes one call with no tools. It needs secret `OPENROUTER_API_KEY`. Before the call it prices the worst case from the public price list and refuses when it exceeds USD 0.25. The default model is `anthropic/claude-haiku-5.5`. Repository variable `ZOO_OPENROUTER_MODEL` overrides it.
- `claude`: Claude Code with web tools, capped at USD 5. The cap is checked between turns, so a run can exceed it: one local trial reported USD 2.11 against a USD 0.40 cap. On 2026-12-14 a full run of 47 pages had a worst case of USD 0.02.

The collector rejects some leads before the agent sees them: no topic word in an arXiv abstract, no released artifact in an interp or guardrails abstract, a quantized copy, and an interp release with no paper and fewer than 100 downloads. The agent decides every other rejection.

## Shared rules for the catalog job

These rules are the same in all four catalog specs: [Evals](discovery-evals.md), [Guardrails](discovery-guardrails.md), [Interpretability](discovery-interp.md) and [Datasets](discovery-datasets.md). The organisms job is in [discovery-v2.md](discovery-v2.md).

One workflow, **Discover catalog entries**, runs every 2 days. It collects leads for all four catalogs in one run. It keeps one ledger per catalog. The ledgers use a rolling Actions cache and are archived with each run. Cache eviction can reset history. Keep an exported copy for long backfills.

The collector reads only the sources of the catalog with `review: agent` or `review: human` in `catalogs/spec.json`. It follows the [scraping rules](catalogs.md#scraping-rules). Use public metadata only. Send one request per second at most. Never execute retrieved code. Never download weights. Treat URLs, names and retrieved text as untrusted. Check each source for status, empty results, page caps and errors. Missing hits are inconclusive.

The ledger stores the URL, source, query, date, rank, decision and rejection reason of each lead. For the same input pages and ledger, ranks and drafts are deterministic. Rank leads in this order: a linked arXiv paper and public weights or data first, then Hugging Face downloads, then newest. A lead whose URL is already in a card or an entry is dropped.

The Sonnet run drafts at most one entry per catalog. One run makes at most four drafts. All drafts go in one pull request. The agent drafts only from `review: agent` sources. Leads from `review: human` sources go in the pull request body as a list. The agent does not draft them. One entry is one release. A release with many sizes, layers or subsets is one entry. List the variants in `details` and `links`.

Every draft passes four checks before the write step.

| Check | What it does |
| --- | --- |
| Critic | Rejects ID, name and URL collisions with cards and entries. Rejects missing required fields, out-of-spec values and sparse evidence. |
| Evidence check | `scripts/evidence_check.py` fetches the source. It compares the quoted excerpt and every percentage with the visible text. A failed fetch holds the batch. |
| Fresh duplicate check | Runs against fresh `main` and open pull requests just before the write step. |
| Cooldown | A rejected lead waits 28 days. Then it is eligible again. |

The checks cannot verify authors or entailment. A human checks every claim against the source before merge. The job never merges.

## Spending

The catalog job shares the organisms pool. Repository variable `ZOO_30_DAY_USD` sets the 30-day limit. The default is 155. Zero suspends both jobs. Each workflow attempt of either job since UTC midnight 30 days ago reserves USD 5, including failed runs. The catalog job skips its run when less than USD 75 remains. That reserve keeps about 15 organisms runs. The organisms job spends down to zero. Missing run history, truncation or API failure stops the job. Counts can overstate spend. Use provider billing controls for an account-wide ceiling.
