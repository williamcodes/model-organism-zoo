# Release proposals for review only

1. Grafting adds a new family. Expand 12 pinned adapter drafts with
   `python3 scripts/ingest.py research/proposals/grafting.json /tmp/grafting`.
   Three additional paths are on hold. Read the manifest locator and check the
   proposed family selector separately. Safetensors filenames were listed on
   the public Hub. No weights were downloaded.
2. Enrich `double-auction-seller-communication` in place. The
   [authors’ README](https://github.com/andyjliu/llm-agent-collusion/tree/2bb2a7e22860160d1fddb5d2e5cb460cc6ec6aff)
   identifies arXiv 2507.01413 and describes the simulator. Propose that pinned
   URL for Code and its `/src/continuous_double_auction/evaluation` and `/data`
   subdirectories for Evaluation and Dataset after checking paths and licenses.
   The simulator requires provider access. No rerun attempted.
3. Expand auction.json with the same command into another directory. Lower
   priority because logs and prompts alone may be insufficient for reproduction.
   Check the GitHub report against the inclusion policy.

Pass `--pending pending.json` with the current array of open PR cards before
review. Recheck dates when opening a card PR. These files are outside publication.

The December 10 backfill also found **auction causal controls** (controls.json).
Prioritize this pair alongside grafting. The pinned README and arXiv abstract
agree on both six-game conditions. The repository documents an upstream patch,
logs and detector outputs. Inspect the original license and separate replaying
saved runs from generating fresh hosted calls.
