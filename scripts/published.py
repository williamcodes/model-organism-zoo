"""Backfill the `published` field (YYYY-MM) on cards. Standard library only.

arXiv papers: the month in the ID (YYMM.NNNNN) is the month of first submission.
Other Paper hosts: the table below, read once from each page on 2026-12-14.
Cards whose date is unknown get no field. Run: python3 scripts/published.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARXIV = re.compile(r"arxiv\.org/(?:abs|pdf)/(\d{2})(\d{2})\.\d{4,5}")

# URL -> (YYYY-MM, where the date came from). Unknown: alignment.anthropic.com/2026/reward-seeker (page shows no date).
KNOWN = {
    "https://aclanthology.org/2026.blackboxnlp-1.62/": "2026-10",  # page metadata: Month October, Year 2026
    "https://alignment.anthropic.com/2025/alignment-faking-mitigations/": "2025-12",  # byline Dec 16, 2025
    "https://alignment.anthropic.com/2025/auditing-mo-replication/": "2025-12",  # byline December 12, 2025
    "https://alignment.anthropic.com/2025/bloom-auto-evals/": "2025-12",  # byline December 19, 2025
    "https://www.anthropic.com/research/agentic-misalignment": "2025-06",  # published_time 2025-06-20
    "https://www.lesswrong.com/posts/mu7eJdesBkKuBycnY/sleeper-agent-backdoor-results-are-messy": "2026-04",  # postedAt 2026-04-28
    "https://doi.org/10.17605/osf.io/rfymg": "2026-04",  # DataCite created 2026-04-20
    "https://huggingface.co/datasets/cds-jb/em-organisms-suite": "2026-07",  # repository created 2026-07-25
    "https://github.com/irajmoradi/offers-not-rumours": "2026-11",  # repository created 2026-11-09
    "https://github.com/para2046/multiagent-collusion-control": "2026-10",  # repository created 2026-10-25
}


def published(card):
    url = card["links"]["Paper"]
    if m := ARXIV.search(url):
        year, month = m[1], m[2]
        return f"20{year}-{month}" if 1 <= int(month) <= 12 else None
    return KNOWN.get(url)


if __name__ == "__main__":
    filled = missing = 0
    for path in sorted((ROOT / "cards").glob("*.json")):
        card = json.loads(path.read_text())
        date = published(card)
        if not date:
            missing += 1
            continue
        out = {}
        for key, value in card.items():
            out[key] = value
            if key == "added":
                out["published"] = date
        if "published" not in out:
            out["published"] = date
        path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
        filled += 1
    print(f"filled {filled}, no date {missing}")
