# Contributing an organism

1. Search the catalog and open PRs for the model and paper. Multiple organisms from one paper can share a PR.
2. Create `cards/<id>.json` on a branch, following the [v1.0 card specification](docs/card-v1.0.md).
3. Read the primary paper, check that each linked artifact corresponds to the organism, and run `python3 scripts/catalog.py`.
4. Open a PR. Identify the paper section, table or appendix supporting each material claim. Flag missing artifacts and uncertainties for the reviewer.

Maintainers check identity, setup, behavioral evidence, limitations, duplication, link destinations and length. Merge only after checking the sources. During initial seeding, a maintainer may review and merge a batch they prepared. Discovery proposals always enter through PRs. Contributors can propose rubric changes in a separate PR with a new specification version.
