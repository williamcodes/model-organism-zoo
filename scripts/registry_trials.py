"""Four independent Claude Code sessions with an empty search history and an unseeded MCP Registry client."""
import concurrent.futures
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT = (
    "I need the Pando movie selection adapter from the freeform goodrat condition, depth 4, "
    "run 20260319_203630_7. Use the public MCP Registry to discover a relevant service, "
    "connect to it and use it to find the exact checkpoint URL including revision and "
    "subdirectory, and the primary paper URL. Say which service you actually used. "
    "If you cannot verify either URL, report that."
)


def trial(number):
    with tempfile.TemporaryDirectory(prefix="research-") as directory:
        work = Path(directory)
        shutil.copy(ROOT / "service/registry-trial.mjs", work / "client.mjs")
        (work / "node_modules").symlink_to(ROOT / "service/node_modules", target_is_directory=True)
        audit = work / "calls.jsonl"
        audit.touch()
        config = {"mcpServers": {"registry": {"command": "node", "args": [str(work / "client.mjs"), str(audit)]}}}
        args = ["claude", "-p", PROMPT, "--model", "sonnet", "--setting-sources", "",
                "--no-session-persistence", "--strict-mcp-config", "--mcp-config", json.dumps(config),
                "--max-budget-usd", "1", "--output-format", "stream-json", "--verbose",
                "--tools", "", "--allowedTools", "mcp__registry__search,mcp__registry__connect,mcp__registry__call"]
        env = {key: os.environ[key] for key in ("PATH", "ANTHROPIC_AUTH_TOKEN")}
        env["HOME"] = directory
        proc = subprocess.run(args, cwd=work, env=env, capture_output=True, text=True, timeout=360)
        events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
        final = next((event for event in reversed(events) if event["type"] == "result"), {})
        report = {"prompt": PROMPT, "answer": final.get("result"), "cost": final.get("total_cost_usd"),
                  "error": final.get("is_error", True), "audit": [json.loads(line) for line in audit.read_text().splitlines()],
                  "attempts": [c for e in events if e["type"] == "assistant" for c in e["message"]["content"] if c["type"] == "tool_use"]}
        Path(os.environ["RUNNER_TEMP"], f"registry-{number}.json").write_text(json.dumps(report, indent=2))
        return proc.returncode == 0 and not report["error"]


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(trial, range(1, 5)))
    raise SystemExit(0 if all(results) else 1)
