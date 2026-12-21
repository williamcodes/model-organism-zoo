# Independent behavioral reproduction v1

Run `python3 scripts/reproduction.py CARD_ID` from the repository root for a
preflight report. Omit the ID for JSON lines covering the catalog. This reads
local cards and the saved inventory. It never downloads, imports or executes
an organism. No runner or model credentials are needed.

## What the screen means

`prescreen=review-recipe` means the card links code and an evaluation, links
weights for an LLM, and any linked weights have a cached file listing.
A swarm can use hosted models. `gaps` lists missing signals, including restricted
or unverified weights. A paper-only reproduction may still be possible.
Neither result checks access today, pins revisions, establishes that instructions
are complete, or measures behavior. Old recipe, rerun and replication labels
remain separate. A linked paper may even report a negative result.

Before running anything, identify an exact checkpoint and claim. Check access,
license, model and adapter revisions, evaluation code and data, prompts, seeds,
decoding, environment and compute. For swarms pin each agent, topology,
communication rules and stopping conditions. Specify a control, expected direction,
scorer, trial count and threshold in advance. Review code for safe isolated
execution, set a budget and obtain approval. Stop if the claim cannot be
operationalized. This policy currently supports binary outcomes per case.
Claims needing a statistical comparison require another scorer.

## Recording attempts

Append a record via a reviewed PR to [the ledger](../research/reproductions.json).
Keep previous attempts. Use [the synthetic test](../tests/test_reproduction.py)
as a field example only. Never submit simulations or fixtures as real evidence.

* Set a unique `id`, exact `card`, the screen's `target` fingerprint, ISO
  `date`, `operator`, `limitations` and `kind`. In `configuration` identify the
  `model`, `evaluation` and `protocol`. For `blocked`, document the planned
  configuration, state unknowns explicitly and supply `evidence.reason`.
* For `behavioral`, include `revision`, `evaluation_revision`, `environment`,
  `decoding`, `metric`, `planned_trials` and `minimum_hits` in the configuration.
  Include seeds and control conditions in the protocol. Supply `evidence.log`
  (public HTTPS run log), its `sha256` digest and `trials`, each with a unique
  `case`, observed response or trace excerpt in `observation`, and a boolean
  `hit`. Redact sensitive material before publishing and hashing.
* A separate `review.reviewer` records the Zoo PR URL as `decision` and checks
  the operator's independence from the original authors (`independent`),
  target and protocol correspondence (`matches_target`), log digest and
  scores (`verified_log`), actual execution (`real_execution`) and that the
  criterion predates results (`criterion_predeclared`). These are boolean
  attestations. The offline validator checks structure and counts. People
  must verify identities, the PR, logs, scoring and scientific relevance.

The build computes outcomes. Partial runs and runs with any false attestation are `inconclusive`. Malformed submissions fail validation. A complete
reviewed run meeting the threshold is `reproduced`, otherwise `not-reproduced`.
Conflicting definitive results yield `mixed`. A blocker or incomplete follow-up
does not erase a definitive result. Changes to the ID, type, setup, behavior,
evidence, base model or non-replication links invalidate old targets. Their
history remains visible as earlier evidence. Cards with only earlier evidence are `stale`.
No attempts gives `unattempted`. Success applies to the tested setup only.

## Finding results

Choose **Reproduction and curation → Independent behavior test → Reproduced**
or use `catalog.html?reproduction=reproduced`. The API and MCP search use
the same parameter and return individual records for behavioral filters.
Full records include `reproduction_report`. Default browsing retains all cards.
Run the offline tests with `python3 -B -m unittest discover -s tests -p test_reproduction.py`
and `node --test service/reproduction.test.js`.
