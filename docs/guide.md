# Documentation

This guide helps safety researchers use the Model Organism Zoo. It starts with the simplest tasks. Each later section is a harder task. Read down to the section you need.

## Quickstart

1. Open the [catalog](catalog.html).
2. Type a word in the **Filter by name** box. Examples: `sycophancy`, `Pando`, `sleeper`.
3. Click a result name to open its card.
4. Click **Paper** on the card to read the source.

You now have an organism, its source, and its limits. Read the **Limitation** line before you rely on a result.

## Find an organism by what it does

Use topics to search by behavior.

1. Open the [catalog](catalog.html).
2. Under **Topics**, click a topic. Example: `Sycophancy`.
3. Click **+ N** to see every topic.
4. Click the topic again to remove it.

A topic groups several fine-grained tags. The tags stay in the card file. Search also matches tags.

## Read a card

Each card shows these items.

| Item | Meaning |
| --- | --- |
| Name | The specific model or agent configuration. |
| Type | `Model` is one model. `Swarm` is several agents. |
| Parameters | Size of the model. For an adapter, the size of the model it loads onto. A value taken from the model name is nominal. |
| Base model | The Hugging Face ID of the model that was changed. Blank means not recorded. |
| License | The license of the released weights. Blank means not recorded. |
| Behavior | What you can study. |
| Setup | The base model and the intervention. |
| Evidence | What the authors observed, with the conditions. |
| Limitation | A material limit on use of the result. |
| Added | The date the card entered the catalog, and the git commit that added it. |

Open **Setup, evidence and limitations** to read the last three sections. A blank field means the card does not record it. A blank field does not mean zero.

## Filter by released artifacts

Under **Evidence and artifacts**, choose one item.

- **Weights**: the organism has a Hugging Face weights link.
- **Code**: the authors released code.
- **Evaluation**: the card links to tests for the behavior.
- **Dataset**: the card links to a dataset the authors released with the organism.
- **Independently reproduced**: a second group reproduced the result.

Combine this filter with a type and a topic. The counts show how many organisms match each choice.

## Filter by tooling

Under **Tooling**, click a library. Examples: `Inspect`, `TransformerLens`, `vLLM`.

The site reads the dependency files and the README of the card's **Code** repository. It tags the card with each listed library it finds. The tags show on the card and in the exports.

Read the result with care. A README mention is not proof of use. One repository can supply many cards, so counts can overstate how many studies use a library. A card with no **Code** link has no tooling tag. The tags come from `tooling.json`. See [Refresh the tooling tags](#refresh-the-tooling-tags).

## Filter by model size

Under **Parameters**, drag the two handles. The scale runs from 0 to 1T+ in steps: 1M, 10M, 100M, 500M, 1B, 3B, 7B, 13B, 34B, 70B and 200B. With both handles at the ends, the filter is off.

While a limit is set, cards without a parameter count are hidden. About 7% of cards have no count (n = 162 of 2,475 at the time of writing). The count is exact when the weights repository states it. It is nominal when only the model name states it. The Details panel of a card does not say which.

The same slider appears on the [Catalogs page](catalogs.html) for the catalogs where a parameter count applies.

## Filter by inference provider

Under **Inference providers**, click a provider. The facet shows only when `inference.json` lists at least one provider.

A provider serves the weights repository of the card, or its base model. The Details panel says which. Few cards have a provider, because most weights are adapters or checkpoints that no provider hosts. See [Refresh the inference providers](#refresh-the-inference-providers).

## Compare organisms in a table

1. Select **Table** at the top right of the results.
2. Click a column name to sort. Click again to reverse the sort.
3. Sort by **Params** to find the smallest model with a given behavior.

The table shows one row for each organism. Grouping by family applies to the list view only.

## Share a result list

The page address stores your filters. Copy the address from the browser. Anyone who opens it sees the same results.

You can also write the address by hand. These parameters work.

| Parameter | Example | Effect |
| --- | --- | --- |
| `type` | `type=Swarm` | Show one type: `Model` or `Swarm`. |
| `q` | `q=sleeper` | Filter by text. |
| `topic` | `topic=Sycophancy` | Show one topic. |
| `base` | `base=Llama` | Show one inferred base-model family. |
| `resource` | `resource=Weights` | Require one artifact type. |
| `tool` | `tool=Inspect` | Show one tooling tag. |
| `group` | `group=1` | Group related checkpoints into families. |
| `view` | `view=table` | Show the table. |
| `sort` | `sort=params:desc` | Sort the table. |

To link one card, add `#` and the card ID to `catalog.html`. Example: `catalog.html#auditbench-flattery-sdf-sft`.

## Export a result list

1. Apply your filters.
2. Click **Export CSV** or **Export JSON**.

The file holds every card that matches, not only the visible page. The file includes the fields in the card, the topics, the inferred base-model families, the citation count, and the commit that added each card.

## Run the site locally

You need Python 3.9 or later. The build uses only the standard library.

```bash
git clone https://github.com/williamcodes/model-organism-zoo
cd model-organism-zoo
python3 scripts/catalog.py
python3 -m http.server --directory _site 8000
```

Open `http://localhost:8000`. The build checks every card. It stops on the first card that breaks the specification.

Use a full clone. In a shallow clone the build cannot find the commit that added each card, and the site omits that reference.

## Load the weights of an organism

Most cards with **Weights** link to a Hugging Face repository. Check the card **Base model** and **License** first.

Download the files.

```python
from huggingface_hub import snapshot_download

path = snapshot_download("OWNER/REPOSITORY")
```

If the repository holds a full model, load it with `transformers`.

```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model = AutoModelForCausalLM.from_pretrained("OWNER/REPOSITORY")
tokenizer = AutoTokenizer.from_pretrained("OWNER/REPOSITORY")
```

If the repository holds a LoRA adapter, load the base model first. Use the base model named in the repository, or in the card **Setup**.

```python
from peft import PeftModel

base = AutoModelForCausalLM.from_pretrained("BASE_MODEL_ID")
model = PeftModel.from_pretrained(base, "OWNER/REPOSITORY")
```

Some weights links point to a sub-folder or a revision. The link has the form `.../tree/REVISION/SUBFOLDER`. Pass `revision="REVISION"` to `from_pretrained`. Pass `subfolder="SUBFOLDER"` to `PeftModel.from_pretrained`. I have not tested every repository. Some repositories need their own loading code. Read the repository README.

## Reproduce the behavior with the released evaluation

1. Open the card.
2. Click **Evaluation**. Click **Code** if the card has no **Evaluation** link.
3. Read the README in that repository. Follow its setup steps.
4. Run the evaluation on the released weights.
5. Compare your rates with the **Evidence** line. Use the same conditions and the same denominator.

A rate from a different prompt set or sampling setting is not a replication. Record your settings. If you reproduce the result, or fail to, tell the maintainers. Independent evidence is the strongest signal in the catalog. See [Add a card](#add-a-card).

## Trace a card to its source commit

Each card records the commit that added it to the catalog.

1. Open the card. Find **Added in** in the details.
2. Click the commit hash. The commit page shows the card file and the pull request.
3. Read the pull request. It names the paper section that supports each claim.

The commit shows when the card entered the catalog. It does not show later edits. Use `git log --follow cards/ID.json` for the full history.

## Add a card

1. Search the catalog and the open pull requests. Check that the organism is new.
2. Create `cards/ID.json`. Use a stable, lowercase ID with hyphens. The filename must match the ID.
3. Follow the [card specification v1.3](https://github.com/williamcodes/model-organism-zoo/blob/main/docs/card-v1.3.md). Set `added` to today's date.
4. Set `params`, `base_model`, `base_model_url` and `license` from the weights repository. For an adapter, read `adapter_config.json`. Use `null` when the value is unknown. Do not guess.
5. Run `python3 scripts/catalog.py`. Fix every error.
6. Open a pull request. Name the paper section, table or appendix that supports each claim.

The [contributing guide](https://github.com/williamcodes/model-organism-zoo/blob/main/CONTRIBUTING.md) lists what reviewers check.

## Add an entry to a catalog

The site has four catalogs besides the organisms: alignment evals, guardrails and classifiers, mechanistic interpretability artifacts and swarm datasets. Open the [Catalogs page](catalogs.html) to see them.

1. Run the scraper to collect leads. Example: `python3 scripts/scrape_catalog.py interp --out leads.json --limit 25`.
2. Pick a lead. Read its source. The scraper only drafts fields. It does not check claims.
3. Create `catalogs/CATALOG/ID.json`. Follow the [catalogs specification](https://github.com/williamcodes/model-organism-zoo/blob/main/docs/catalogs.md). Fill the `details` fields of the catalog.
4. Run `python3 scripts/catalog.py`. Fix every error.
5. Open a pull request. Name the source section for each claim.

## Add a topic or a family

Cards keep fine-grained tags. The site shows higher-level topics.

Each group in `topics.json` has an `emoji`. The site shows it beside the topic. The build rejects a group without one.

To map a new tag, add it to a group in `topics.json`. The build warns about an unmapped tag. The site lists that card under **Other**.

To group related checkpoints, add an entry to `families.json`. Give it a name and a summary. Then give either a `prefix` (a card ID prefix) or a `paper` (a primary paper URL). The build rejects overlapping and empty families.

## Refresh the popularity data

The home page reads `popularity.json`. It holds download counts from Hugging Face and citation counts from Semantic Scholar. The build makes no network request.

```bash
python3 scripts/popularity.py
git add popularity.json
```

Commit the result. The script needs network access. The citation counts on cards come from the same file.

## Refresh the inference providers

The site reads `inference.json`. It lists the Hugging Face inference providers for each linked weights repository and base model. The build makes no network request.

```bash
python3 scripts/inference.py
git add inference.json
```

The script sends one request per second and waits when Hugging Face answers 429. It saves as it goes, so an interrupted run resumes. A full run takes about 15 minutes for 709 repositories. Delete `inference.json` to refresh every entry. Commit the result.

## Refresh the tooling tags

The site reads `tooling.json`. It maps each GitHub **Code** repository to the libraries its files name. The build makes no network request.

```bash
python3 scripts/tooling.py
git add tooling.json
```

Commit the result. The script needs network access. To track a new library, add it to `LIBRARIES` in `scripts/tooling.py` and run the script again.

## Run the daily discovery workflow

A GitHub Actions workflow proposes new cards each day. A maintainer can run it by hand for one paper.

1. Open the **Discover organisms** workflow on GitHub.
2. Select **Run workflow**.
3. Enter a primary paper URL.
4. Read the pull request the workflow opens. Check every claim against the paper. Check every link.

The agent can be wrong. Review its cards as you would review a stranger's pull request.

## Simulations

Simulations are runnable setups that reproduce an organism. This list is empty. No simulation has been added yet.

*(None yet.)*
