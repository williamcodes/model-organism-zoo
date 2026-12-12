"""Refresh popularity.json from public metrics using the standard library.

Each organism gets the citation count of its primary paper (Semantic Scholar),
the all-time downloads of its released weights (Hugging Face), and the stars on
its code repository (GitHub). Run this by hand and commit the result. The site
build reads the committed snapshot and makes no network requests.
"""
import datetime
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = {}


def fetch(url):
    if url not in CACHE:
        request = urllib.request.Request(url, headers={"User-Agent": "catalog-metrics"})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    CACHE[url] = json.load(response)
                break
            except urllib.error.HTTPError as error:
                if error.code != 429 or attempt == 4:
                    raise
                time.sleep(5 * (attempt + 1))
    return CACHE[url]


def metrics(links):
    found = {}
    paper = re.fullmatch(r"https://arxiv\.org/abs/([\d.]+)(?:v\d+)?", links["Paper"])
    if paper:
        url = f"https://api.semanticscholar.org/graph/v1/paper/arXiv:{paper[1]}?fields=citationCount"
        found["citations"] = fetch(url)["citationCount"]
    weights = re.match(r"https://huggingface\.co/([^/]+/[^/]+)", links.get("Weights", ""))
    if weights:
        found["downloads"] = fetch(f"https://huggingface.co/api/models/{weights[1]}?expand[]=downloadsAllTime")["downloadsAllTime"]
    code = re.match(r"https://github\.com/([^/]+/[^/]+)", links.get("Code", ""))
    if code:
        found["stars"] = fetch(f"https://api.github.com/repos/{code[1]}")["stargazers_count"]
    return found


if __name__ == "__main__":
    organisms = {}
    for path in sorted((ROOT / "cards").glob("*.json")):
        card = json.loads(path.read_text())
        organisms[card["id"]] = metrics(card["links"])
        print(card["id"], organisms[card["id"]])
    snapshot = {"updated": datetime.date.today().isoformat(), "organisms": organisms}
    (ROOT / "popularity.json").write_text(json.dumps(snapshot, indent=2) + "\n")
