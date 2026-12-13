# Curation policy and card schema 2.0

Keep the [1.1 fields and limits](card-v1.1.md), set version to `2.0` and add a
`curation` object. Versions 1.0 and 1.1 remain valid. The build enriches their
public representations in memory without changing source IDs, dates or prose.
For a machine-readable example run
`PYTHONPATH=scripts python3 -c 'from catalog import *; print(json.dumps(derive(catalog()[0]),indent=2))'`.

Include identifiable interventions or environments with a primary report of observed
alignment-relevant behavior. Require the base or agent roles, conditions, outcome
and material limitation. Distinguish induced behavior from naturally occurring
behavior. Reject generic benchmarks, opinions and duplicates without a distinct
configuration. Group variants sharing an experimental setup, retaining distinct
IDs for seeds or checkpoints with distinct artifacts. Do not silently pool results.
Flag borderline legacy records for decision. Never remove or renumber them during migration.

Each axis below is required and accepts `unknown` (insufficient information).
No overall quality score is implied.

| Axis | Values and interpretation |
| --- | --- |
| availability | weights-linked takes precedence over code-linked. restricted requires an access citation. Links do not imply downloads work. |
| reproducibility | recipe-linked means Code and Evaluation links only. rerun requires a run log with revisions, conditions and results. |
| evidence | reported or quantified (percentage or count with denominator in evidence). Check whether the unit is the checkpoint, condition or paper. |
| controls | mentioned flags control, baseline or counterfactual wording. matched requires a justified comparator. |
| replication | linked identifies a candidate report. independent requires checking separate authors, matching setup and outcome, including disagreements. |
| validity | proxy-discussed requires a cited threat to interpretation. tested requires a discriminating test against an alternative explanation. |
| compute | cpu, single-gpu, multi-gpu or hosted. Cite hardware, memory or provider, task and scale. Never infer from a model name. |

Use policy `2.0`. For review `automated`, use the exact output of
`scripts/curation.py:derive`. Provenance identifies the input fields on that ID.
For `human-reviewed`, provenance is an object with reviewer, ISO date, decision
(permanent review URL), and citations keyed by every known axis with source and
section, table or artifact revision. Maintainers verify these records against the
review before merge. Schema validation cannot authenticate a reviewer.
No state denotes endorsement. Discovery may only submit automated or legacy records.
Reassess citations after source or claim changes. Publish only through reviewed PRs.

## Maintainer audit

Build then run `python3 scripts/audit.py` to replay the recorded metadata.
Use `--refresh` explicitly for public reads. Inspect research/audit.json in priority
order. P1 covers missing titles, unclear setup cues, replication or reused weights.
P2 covers other flags. P3 still needs claim-by-claim review. Inspect each source's
cards, compare reported numbers with tables and limitations, check the family
summary against common tags and source boundaries, and resolve topic or artifact
exceptions in a PR. The setup and abstract vocabulary tests are triage heuristics.
An HTTP success is transport evidence only. One URL per source and link label
is sampled in card ID order. Redirects are left unresolved. Check all remaining
paths, licenses and checkpoints before asserting availability.
