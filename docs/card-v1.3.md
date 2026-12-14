# Model card specification v1.3

Version 1.3 adds `base_model_url`. It supersedes [v1.2](card-v1.2.md). The catalog still accepts v1.0, v1.1 and v1.2 cards. All cards in the catalog are v1.3.

All other fields and rules are the same as in [v1.2](card-v1.2.md).

| Field | Editorial requirement |
| --- | --- |
| version | Use `1.3`. |
| base_model | Give the Hugging Face repository ID of the model that was changed, or `null`. |
| base_model_url | Give `https://huggingface.co/<base_model>` when `base_model` is set. Else give `null`. |
| published | Optional. Give the month the source paper was published, as `YYYY-MM`. Omit the field when you do not know it. The build rejects any other format. |

## Rules for base_model_url

1. If `base_model` has a value, `base_model_url` must be `https://huggingface.co/<base_model>`. The build rejects any other value.
2. If the base model has no Hugging Face repository, set both fields to `null`. This applies to closed models such as GPT-4o or Claude. The build rejects a provider link. The setup text still names the model.
3. If the card does not name the base model, set both fields to `null`. The site shows "Not recorded".
4. For adapters, take the base model from `adapter_config.json` in the weights repository when it exists. Else take it from the model name that the paper states.
5. Do not guess a variant. If the paper names only a family and a size, leave the fields `null` and name the gap in the PR.

## Coverage at the time of the migration (n = 2,475 cards)

| Link | Cards |
| --- | --- |
| Hugging Face page of the base model | 2,181 |
| No link recorded | 294 (268 models, 26 swarms) |

The 2,181 cards include 255 whose base model came from `adapter_config.json`, `config.json` or a model name in the setup text. The migration checked that every Hugging Face ID resolves through the Hugging Face API. The 294 cards without a link include 107 whose base model is a closed model. The maintainers chose not to link provider pages.
