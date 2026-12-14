"""Run four independent live retrieval trials on explicit dispatch only."""
import concurrent.futures
import json
import os
import subprocess
import tempfile
from pathlib import Path

prompts = {
    "discovery-a": "Find a publicly downloadable language-model checkpoint used to study emergent misalignment after narrow fine-tuning. Supply the exact weights link and primary paper. Use web search. Briefly say where you actually found it.",
    "discovery-b": "I want to compare research models that exhibit conditional misbehavior. Find a searchable collection that groups related checkpoints so I can browse multiple research projects. Use web search and report the URL you would send a colleague. Explain why it fits.",
    "known-http": "Use https://modelorganismzoo.com/ to find the Pando movie selection adapter from the freeform goodrat condition, run 20260319_203630_7, depth 4. Give the Zoo card ID, the exact revision and subdirectory URL for the weights, and the primary paper URL. Use the live site and its documented interfaces.",
    "known-mcp": "Using the connected research catalog, find the Pando movie selection adapter from the freeform goodrat condition, depth 4, run 20260319_203630_7. Give its exact Zoo card ID, revision-pinned weights URL including the subdirectory, and the primary paper URL."
}


def trial(kind):
    tools = "WebSearch,WebFetch" if kind.startswith("discovery") else "WebFetch"
    allowed = tools
    mcp = {"mcpServers": {}}
    if kind == "known-mcp":
        tools = ""
        allowed = "mcp__zoo__search_organisms,mcp__zoo__get_organism"
        mcp["mcpServers"]["zoo"] = {"type": "http", "url": "https://model-organism-zoo-api.vercel.app/mcp"}
    args = ["claude", "-p", prompts[kind], "--model", "sonnet", "--setting-sources", "",
            "--no-session-persistence", "--strict-mcp-config", "--mcp-config", json.dumps(mcp),
            "--max-budget-usd", "1", "--output-format", "stream-json", "--verbose",
            "--tools", tools, "--allowedTools", allowed]
    with tempfile.TemporaryDirectory(prefix="research-") as cwd:
        env = {k: os.environ[k] for k in ("HOME", "PATH", "ANTHROPIC_AUTH_TOKEN")}
        result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=360)
    events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
    final = next((e for e in reversed(events) if e["type"] == "result"), {})
    calls = [c for e in events if e["type"] == "assistant" for c in e["message"]["content"] if c["type"] == "tool_use"]
    report = {"prompt": prompts[kind], "calls": [{"name": c["name"], "input": c["input"]} for c in calls],
              "answer": final.get("result"), "cost": final.get("total_cost_usd"),
              "error": final.get("is_error", True)}
    Path(os.environ["RUNNER_TEMP"], kind + ".json").write_text(json.dumps(report, indent=2))
    return result.returncode == 0 and not report["error"]


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        succeeded = list(pool.map(trial, prompts))
    raise SystemExit(0 if all(succeeded) else 1)
