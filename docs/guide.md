# Documentation

This guide helps safety researchers use the Model Organism Zoo.

## Quickstart

1. Open the [catalog](catalog.html).
2. Type a word in the **Filter by name** box. Examples: `sycophancy`, `sleeper`.
3. Click a result to open its card.
4. Click **Paper** to read the source.

Read the **Limitation** line before you rely on a result.

## Find an organism

Under **Topics**, click a topic. Click **+ N** to see every topic. A topic groups several tags. Search also matches tags.

## Read a card

| Item | Meaning |
| --- | --- |
| Type | `Model` is one model. `Swarm` is several agents. |
| Parameters | Size of the model. For an adapter, the size of the model it loads onto. |
| Base model | The Hugging Face ID of the model that was changed. |
| Behavior | What you can study. |
| Setup, Evidence, Limitation | Open **Details** to read them. |
| Added | The date and git commit that added the card. |

A blank field means the card does not record it. It does not mean zero.

## Filters

- **Evidence and artifacts**: Weights listed, Code, Evaluation, Dataset or Replication linked. **Weights listed** keeps cards whose weights link showed weight files when a script last checked it. Each card page gives the result and the date of that check, including restricted access.
- **Tooling**: libraries named in the dependency files or README of the card's Code repository. A README mention is not proof of use.
- **Inference providers**: providers that serve the weights or the base model.
- **Parameters**: drag the two handles. At both ends (<100M and >1T) the filter is off. While a limit is set, cards without a parameter count are hidden. About 7% of cards have no count (n = 162 of 2,475).

## Table, share and export

- Select **Table** to sort by a column.
- The page address stores your filters. Copy it to share a result list.
- Link one card with `card.html?id=CARD-ID`. Older `catalog.html#CARD-ID` links redirect there.
- **Export CSV** and **Export JSON** save every matching card.

## Run the site locally

You need Python 3.9 or later and a full git clone.

```bash
python3 scripts/catalog.py
python3 -m http.server --directory _site 8000
```

Open `http://localhost:8000`. The build stops on the first card that breaks the specification.

## Load the weights

Check the card **Base model** and **License** first.

```python
from transformers import AutoModelForCausalLM

model = AutoModelForCausalLM.from_pretrained("OWNER/REPOSITORY")
```

For a LoRA adapter, load the base model first, then use `PeftModel.from_pretrained(base, "OWNER/REPOSITORY")`. For a link of the form `.../tree/REVISION/SUBFOLDER`, pass `revision` and `subfolder`. Some repositories need their own loading code. Read their README.

## Reproduce a result

1. Open the card. Click **Evaluation**, or **Code** if there is no Evaluation link.
2. Follow the README of that repository.
3. Compare your rates with the **Evidence** line. Use the same conditions.

Use **Reproduction** to filter by independent behavior test. **Reproduced** shows individual checkpoints with a reviewed independent success and no conflicting result for that target. The documentation screen checks links and cached manifests only. Open the card’s **Independent behavior test** link for the record. See the [attempt policy](https://github.com/williamcodes/model-organism-zoo/blob/main/docs/reproduction.md) to report successes, failures or blockers.

## Add a card

1. Check that the organism is new.
2. Create `cards/ID.json`. The filename must match the ID.
3. Follow the [card specification v1.3](https://github.com/williamcodes/model-organism-zoo/blob/main/docs/card-v1.3.md). Use `null` for unknown values.
4. Run `python3 scripts/catalog.py`. Fix every error.
5. Open a pull request. Name the paper section that supports each claim.

See the [contributing guide](https://github.com/williamcodes/model-organism-zoo/blob/main/CONTRIBUTING.md).

## Maintain the data

- **Topics**: map a new tag in `topics.json`. Each group needs an `emoji`.
- **Families**: add a name, a summary and a `prefix` or `paper` to `families.json`.
- **Refresh**: run `python3 scripts/popularity.py`, `scripts/inference.py` or `scripts/tooling.py`. Commit the JSON file. These scripts need network access. The build does not.
- **Weekly discovery**: a GitHub Actions workflow opens pull requests with new cards. Check every claim and link. The agent can be wrong.
