"""Refresh popularity.json from public metrics using the standard library.

Organisms with released weights get their all-time downloads from Hugging Face.
Primary papers on arXiv get their title and citation count from Semantic
Scholar. The Refresh popularity workflow runs this and proposes the result. The
site build reads the committed snapshot and makes no network requests.
"""
import datetime
import json
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fetch(url, body=None):
    """Return parsed JSON, or None when the source has no record."""
    headers = {"User-Agent": "catalog-metrics", "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body else None
    for attempt in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code in (401, 404):
                return None
            if error.code != 429 or attempt == 7:
                raise
            time.sleep(10 * (attempt + 1))


if __name__ == "__main__":
    cards = [json.loads(path.read_text()) for path in sorted((ROOT / "cards").glob("*.json"))]

    urls = sorted({card["links"]["Paper"] for card in cards})
    arxiv = {url: m[1] for url in urls if (m := re.fullmatch(r"https://arxiv\.org/abs/([\d.]+)(?:v\d+)?", url))}
    found = fetch("https://api.semanticscholar.org/graph/v1/paper/batch?fields=title,citationCount",
                  {"ids": [f"arXiv:{number}" for number in arxiv.values()]})
    papers = {url: {"title": paper["title"], "citations": paper["citationCount"]}
              for url, paper in zip(arxiv, found) if paper}

    def downloads(card):
        weights = re.match(r"https://huggingface\.co/([^/]+/[^/]+)", card["links"].get("Weights", ""))
        model = weights and fetch(f"https://huggingface.co/api/models/{weights[1]}?expand[]=downloadsAllTime")
        return card["id"], model and model["downloadsAllTime"]

    with ThreadPoolExecutor(8) as pool:
        organisms = {name: {"downloads": count} for name, count in pool.map(downloads, cards) if count is not None}

    snapshot = {"updated": datetime.date.today().isoformat(), "papers": papers, "organisms": organisms}
    (ROOT / "popularity.json").write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(organisms)} organisms with downloads, {len(papers)} of {len({c['links']['Paper'] for c in cards})} papers with citations")
