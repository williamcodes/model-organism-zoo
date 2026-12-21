"""Refresh tooling.json: which research libraries each linked Code repository names.

For every GitHub repository linked as Code on a card, read its dependency files and
README from the default branch. Record each library from LIBRARIES that the files name.
A library named only in a README is still recorded, so a mention is not proof of use.
Run this by hand and commit the result. The site build reads the committed file and
makes no network requests. Repositories with no readable file get no entry.
"""
import datetime
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ["pyproject.toml", "requirements.txt", "setup.py", "setup.cfg", "environment.yml", "README.md", "readme.md"]
LIBRARIES = {
    "Inspect": r"inspect[-_]ai|inspect[-_]evals",
    "ControlArena": r"control[-_ ]?arena",
    "Petri": r"\bpetri\b",
    "Bloom": r"safety-research/bloom|\bbloom-evals\b",
    "lm-evaluation-harness": r"lm[-_]eval|lm-evaluation-harness",
    "TransformerLens": r"transformer[-_]lens",
    "SAELens": r"sae[-_]lens",
    "nnsight": r"\bnnsight\b",
    "vLLM": r"\bvllm\b",
}


def read(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "catalog-tooling"}), timeout=20) as response:
            return response.read().decode("utf-8", "replace")
    except Exception:
        return ""


def scan(repo):
    text = "\n".join(read(f"https://raw.githubusercontent.com/{repo}/HEAD/{name}") for name in FILES)
    return repo, [lib for lib, pattern in LIBRARIES.items() if re.search(pattern, text, re.I)]


if __name__ == "__main__":
    cards = [json.loads(path.read_text()) for path in sorted((ROOT / "cards").glob("*.json"))]
    repos = sorted({m[1] for card in cards if (m := re.match(r"https://github\.com/([^/]+/[^/#?]+)", card["links"].get("Code", "")))})
    with ThreadPoolExecutor(8) as pool:
        found = {repo: libs for repo, libs in pool.map(scan, repos) if libs}
    snapshot = {"updated": datetime.date.today().isoformat(), "libraries": list(LIBRARIES), "repos": found}
    (ROOT / "tooling.json").write_text(json.dumps(snapshot, indent=2) + "\n")
    print(f"{len(found)} of {len(repos)} repositories name a listed library")
