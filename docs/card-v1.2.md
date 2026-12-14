# Model card specification v1.2

Superseded by [v1.3](card-v1.3.md), which adds `base_model_url`.

Version 1.2 adds `params`, `base_model` and `license`, so every card carries the same fields. It supersedes [v1.1](card-v1.1.md). The catalog still accepts v1.0 and v1.1 cards. All cards in the catalog are v1.2.

Each JSON file in `cards/` describes one identifiable model or agent configuration. Use one stable lowercase, hyphenated ID per organism. Match the filename to the ID. A paper can support several cards when the setups are meaningfully different. Include an organism when a primary source describes the setup and reports a behavior relevant to alignment research.

| Field | Editorial requirement |
| --- | --- |
| version, id, name | Use version `1.2`, a stable ID, and a specific display name. |
| added | Give the date the card entered the catalog as `YYYY-MM-DD`. Set it once when you open the PR. Do not change it when you revise the card. The site shows it on the card. |
| params | Give the parameter count of the model as a positive integer, or `null`. For an adapter, give the size of the model it loads onto. Prefer the exact count from the weights repository. When only the model name states the size, use the nominal value (for example 70000000000 for "70B"). Use `null` for swarms and when the size is unknown. |
| base_model | Give the ID of the model that was changed, as a Hugging Face repository ID, or `null`. |
| license | Give the license of the released weights, as the identifier the weights repository states (for example `apache-2.0`), or `null`. |
| type | Choose `LLM` or `Swarm`. Keep the stored value `LLM`. The site shows it as "Model". |
| tags | Give one to six fine-grained, searchable tags. Reuse existing tags when applicable. Map every new tag to at least one higher-level topic in `topics.json`. The site shows the topics, not the tags, and lists an unmapped tag under "Other". |
| behavior | Identify what a researcher can study with the organism. |
| setup | Identify the base model and intervention. For swarms, describe agent roles, communication, and conditions. |
| evidence | Attribute the observation to its source. Preserve the experimental conditions and denominator for any rate. |
| limitation | Identify a material limit on interpretation, reproduction, or access. |
| links | Require a primary Paper URL. Add direct Code, Weights (including adapters), Evaluation, Dataset, Project, and Independent replication URLs wherever available. Use the last label for independent evidence on this organism. |

Keep the title and four prose fields within 200 words total. Aim for 80–120 words. Describe results in your own words. Cite released artifacts directly. Omit unavailable links. A code link can support the evaluation filter when a separate Evaluation link points to the relevant tests. Authors' evidence and independent replication are distinct.

Do not guess `params`, `base_model` or `license`. A `null` means the card does not record the value. The site shows "Not recorded".

The git commit that added a card is not a card field. The build reads it from git history, so build with a full clone. The site links it from the card.

Cards keep their fine-grained tags. Changes to `topics.json` or to display labels do not change the card schema and do not need a new specification version.

Publish revised specifications under new versioned filenames. A schema change must preserve support for existing versions or migrate affected cards in the same PR.
