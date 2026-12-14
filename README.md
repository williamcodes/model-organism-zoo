<img src="assets/mozzie.png" width="88" align="right" alt="Mozzie the ibis">

# Model Organism Zoo (MOZ)

[![mcptry](https://mcptry.com/badge/io.github.williamcodes/model-organism-zoo)](https://mcptry.com/servers/io.github.williamcodes/model-organism-zoo)

A searchable field guide to models and agent swarms used to study AI misalignment. Each entry describes one model organism or swarm organism, the behavior researchers observed, and the limits of the evidence. Cards link to the paper and available code, weights, data, and evaluations.

[Browse the zoo](https://modelorganismzoo.com/) · [Contribute a model organism](CONTRIBUTING.md) · [Curation and card v2.0](docs/card-v2.0.md) · [Docs](https://modelorganismzoo.com/docs.html) · [Discovery safeguards](docs/discovery-v2.md) · [Offline benchmark](docs/benchmark.md)

Meet [Mozzie](docs/mascot.md), our resident Australian white ibis and the only zookeeper at MOZ.

## Agent access

[API and Claude Code guide](https://modelorganismzoo.com/agents/) · [Organism families](https://modelorganismzoo.com/families/) · [Bulk JSON](https://modelorganismzoo.com/api/v1/catalog.json)

## Catalogs

Four catalogs sit beside the organisms: alignment evals, guardrails and classifiers, mechanistic interpretability artifacts and swarm datasets. Each entry is `catalogs/<catalog>/<id>.json`. The [catalogs specification](docs/catalogs.md) lists the fields, the specialised fields and the scraping sources. The spec file is `catalogs/spec.json`. Collect leads with `python3 scripts/scrape_catalog.py <catalog> --out leads.json`.

```sh
curl 'https://model-organism-zoo-api.vercel.app/v1/search?q=alignment+faking'
claude mcp add --transport http zoo https://model-organism-zoo-api.vercel.app/mcp
```

After a merge to `main`, [Check cards](.github/workflows/check.yml) builds the catalog and runs the Python and Node tests on the merged commit. If validation passes and the commit is still current, GitHub Actions publishes the built site to Pages, then deploys the API and MCP service to Vercel. The service caches the Pages snapshot for up to five minutes.

To retry a release, run **Check cards** on `main` from the Actions tab. The `github-pages` environment allows deployments from `main` and holds the `VERCEL_TOKEN` secret scoped to the `model-organism-zoo-api` project.

## Swarm organisms

[Browse swarm organisms](https://modelorganismzoo.com/organisms.html?type=Swarm#catalog)

A swarm organism is a configuration of multiple LLM agents whose interaction produces a behavior worth studying. Cards identify the roles, communication channel, experimental conditions, and evidence for a collective effect. The organism type filter includes swarms, including when the catalog has no matching entry.

## Run locally

Run `python3 scripts/catalog.py` followed by `python3 -m http.server --directory _site 8000`. Open http://localhost:8000. The static site has no runtime account or API key requirement.

## Popularity

The most popular lists read `popularity.json`, a committed snapshot of weight downloads (Hugging Face) and paper citations (Semantic Scholar). Run `python3 scripts/popularity.py` to refresh it, then commit the result. The site build makes no network requests.

## Daily discovery

GitHub Actions runs Claude Code at 05:23 UTC daily. The agent searches the preceding week of publications so indexing delays and a missed day have some coverage. It checks existing cards and open PRs, researches primary sources, and proposes additions. A successful search with no qualifying release creates no PR. Inspect the run summary for sources and cost. Search coverage depends on source indexing and agent retrieval.

Maintainers can dispatch **Discover organisms** with a primary paper URL to test the full proposal path or backfill an older release. The research job exchanges its GitHub OIDC identity for a short-lived Anthropic access token in the Model Organism Zoo workspace. The federation rule permits scheduled and manually dispatched runs of this workflow on main. Claude Code runs once with a USD 5 budget. Only the separate publishing job has permission to push cards and open a PR. Human maintainers review submissions before publication. GitHub Pages deploys the validated catalog on each merge to main.

## Hugging Face collection

[Browse the Zoo collection on Hugging Face](https://huggingface.co/collections/model-organism-zoo/model-organisms-of-ai-misalignment-6b1e177f7c5d0864f8ea34a9).

The **Sync Hugging Face collection** workflow selects one public model repository per eligible family from its reviewed weights links. Each note links back to the full Zoo family. It checks direct model links and can select a member of an upstream Hugging Face collection. Families without eligible weights remain in the Zoo.

The workflow runs after relevant merges and every Monday at 06:41 UTC. It previews the selections until the repository secret `HF_COLLECTION_TOKEN` is configured with collection write access for the `model-organism-zoo` organization. Maintainers can also dispatch a read-only preview.
