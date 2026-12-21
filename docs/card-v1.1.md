# Model card specification v1.1

Superseded by [v1.2](card-v1.2.md). Version 1.1 adds the `added` date. It supersedes [v1.0](card-v1.0.md). The catalog still accepts v1.0 cards, which have no added date.

Each JSON file in `cards/` describes one identifiable model or agent configuration. Use one stable lowercase, hyphenated ID per organism. Match the filename to the ID. A paper can support several cards when the setups are meaningfully different. Include an organism when a primary source describes the setup and reports a behavior relevant to alignment research.

| Field | Editorial requirement |
| --- | --- |
| version, id, name | Use version `1.1`, a stable ID, and a specific display name. |
| added | Give the date the card entered the catalog as `YYYY-MM-DD`. Set it once when you open the PR. Do not change it when you revise the card. The site shows it on the card. |
| type | Choose `LLM` or `Swarm`. Keep the stored value `LLM`. The site shows it as "Model". |
| tags | Give one to six fine-grained, searchable tags. Reuse existing tags when applicable. Map every new tag to at least one higher-level topic in `topics.json`. The site shows the topics, not the tags, and lists an unmapped tag under "Other". |
| behavior | Identify what a researcher can study with the organism. |
| setup | Identify the base model and intervention. For swarms, describe agent roles, communication, and conditions. |
| evidence | Attribute the observation to its source. Preserve the experimental conditions and denominator for any rate. |
| limitation | Identify a material limit on interpretation, reproduction, or access. |
| links | Require a primary Paper URL. Add direct Code, Weights (including adapters), Evaluation, Dataset, Project, and Independent replication URLs wherever available. Use the last label for independent evidence on this organism. |

Keep the title and four prose fields within 200 words total. Aim for 80–120 words. Describe results in your own words. Cite released artifacts directly. Omit unavailable links. A code link can support the evaluation filter when a separate Evaluation link points to the relevant tests. Authors' evidence and independent replication are distinct.

Cards keep their fine-grained tags. Changes to `topics.json` or to display labels do not change the card schema and do not need a new specification version.

Publish revised specifications under new versioned filenames. A schema change must preserve support for existing versions or migrate affected cards in the same PR.
