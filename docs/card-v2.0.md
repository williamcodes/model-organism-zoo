# Curation policy and card schema 2.0

Keep the [1.1 fields and limits](card-v1.1.md), set version to `2.0` and add a
`curation` object. The `params`, `base_model` and `license` fields of [v1.2](card-v1.2.md) are
optional in 2.0. Discovery proposes v1.2 cards, which carry them. Versions 1.0 and 1.1 remain valid. The build enriches their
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

### Dated observations in public results

Source validation compares the submitted automated fields to derive(). The build
then attaches observations to the public copy only. Keep generated fields out of
source cards. For a Weights URL present in research/inventory.json, artifact
and artifact_date record the manifest screen. files-listed means a common
weight filename extension inside the exact linked revision and subdirectory,
path-only means other files were listed, restricted denotes a gated or disabled
release, and redirect means the destination was left unresolved. A repository
listing does not prove the file belongs to the claimed intervention. Unlisted
or new URLs default to unknown. The artifact filter is independent of Code
and Evaluation links. Automated starts prefer listed files, then unrestricted
records, more resource labels and finally ID. The alternative uses a different
setup where available and can share pooled evidence.

For automated metadata only, a restricted manifest supersedes weights-linked.
The compute_source note cites reported hardware for the specified task and
paper version. Minimum requirements and other tasks remain unknown. Student
models do not inherit their teachers’ hardware. A proxy-discussed wording
match directs readers to an explicit limitation on inference. It is a suggestion
pending human examination. Automated signals cannot establish construct validity.
