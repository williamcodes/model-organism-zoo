# Amendment: remaining games run on a rented GPU

Written 2026-12-18 after 7 of 80 scored games, before any further game.

The local run was stopped after seed 20000 (all four cells) and seed 20001
(wiki N=2, control N=2, wiki N=16). The remaining 73 games run against the same
model on a RunPod GPU pod. `protocol.md`, `harness.py` and `analyze.py` are
unchanged, so every game file carries the same three hashes.

## What stays the same

- Model `qwen2.5:7b`, Q4_K_M. The pod's copy must report manifest digest
  `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` or the run stops.
- Ollama 0.40.18 (official `ollama/ollama:0.40.18` image), 4 parallel slots.
- All decoding options, prompts, seeds, the parser, the metric and the analysis.
- The harness runs on the same Mac and writes to the same `games/` folder. It
  reaches the pod's Ollama through an SSH tunnel to `127.0.0.1:11434`.

## What differs

- Seeds 20000 and 20001 (7 games) ran on an Apple M1 Pro with Metal. The other
  games run on an NVIDIA GPU with CUDA. Floating-point results differ between the
  two backends, so a given sampling seed need not give the same text on both.
- The game files do not record which machine served them. The split is by finish
  time: games finished before 2026-12-18T19:00 local time ran on the Mac.

## Why this does not change the analysis

Each seed's N=2 and N=16 wiki games are compared with each other. Seed 20000's
pair ran entirely on the Mac. Seed 20001's wiki pair also ran entirely on the Mac
(only its N=16 control runs on the pod). Every later pair runs entirely on the
pod. No hit or miss compares games from different hardware. Pooled rates do mix
the two, which the results note.
