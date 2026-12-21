# Contributing a model organism

1. Search the catalog and open PRs for the model and paper. Multiple organisms from one paper can share a PR.
2. Create `cards/<id>.json` on a branch, following the [v1.3 card specification](docs/card-v1.3.md), including the `added` date (today, `YYYY-MM-DD`), the `published` month of the source paper (`YYYY-MM`, optional) and the `params`, `base_model`, `base_model_url` and `license` fields (`null` when unknown).

To add an eval, a guardrail, an interpretability artifact or a swarm dataset, contribute to [GlassBay](https://github.com/one-2/glassbay).
3. Read the primary paper, check that each linked artifact corresponds to the organism, and run `python3 scripts/catalog.py`.
4. Open a PR. Identify the paper section, table or appendix supporting each material claim. Flag missing artifacts and uncertainties for the reviewer.

Cards keep fine-grained tags. `topics.json` maps each tag to the higher-level topics the site displays. If your card adds a new tag, add it to a topic there. The build warns about unmapped tags, and the site lists those cards under "Other".

Maintainers check identity, setup, behavioral evidence, limitations, duplication, link destinations and length. Merge only after checking the sources. During initial seeding, a maintainer may review and merge a batch they prepared. Discovery proposals always enter through PRs. Contributors can propose rubric changes in a separate PR with a new specification version.

### Model organism families

Related checkpoints keep their own card IDs and permalinks. Add a named family and a short description to `families.json` when several cards represent variants of the same research setup. Use a stable card ID prefix for families spanning papers. Use a primary paper URL when all cards from that release belong together. Unassigned cards appear individually. The catalog build rejects overlapping and empty groups.

For structured evidence use [curation policy 2.0](docs/card-v2.0.md).
The build derives automated metadata for older cards. Preserve IDs and added dates.
