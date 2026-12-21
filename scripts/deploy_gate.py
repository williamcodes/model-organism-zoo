"""Decide whether a Check cards run deploys the API and MCP service to Vercel.

Vercel refuses a deployment whose checked commit was authored by someone outside the
team, and the commits that scripts/automerge.py merges are authored by github-actions[bot].
Those merges change only cards and popularity.json, which the service reads from the
published site at request time, so they give Vercel nothing new to deploy.

The deploy is skipped only when both hold: github-actions[bot] started the run by
dispatch, and the checked commit changes nothing under service/. Every other run deploys,
including any run where the changed files cannot be read.
"""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOT = "github-actions[bot]"


def changed(root=ROOT):
    """Paths the checked commit changed against its first parent, or None when unknown."""
    run = subprocess.run(["git", "diff", "--name-only", "-z", "HEAD^1", "HEAD"], cwd=root, capture_output=True, text=True)
    return [path for path in run.stdout.split("\0") if path] if run.returncode == 0 else None


def needs_vercel(event, actor, paths):
    automated = event == "workflow_dispatch" and actor == BOT
    return not automated or paths is None or any(path.startswith("service/") for path in paths)


if __name__ == "__main__":
    deploy = needs_vercel(os.environ["GITHUB_EVENT_NAME"], os.environ["GITHUB_ACTOR"], changed())
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        print("deploy=" + str(deploy).lower(), file=f)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
        print("Vercel deploy runs." if deploy else "Vercel deploy skipped: an automated merge that changes nothing under service/.", file=f)
