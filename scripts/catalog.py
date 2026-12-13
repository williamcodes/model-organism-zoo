"""Validate source cards and build the static site using the standard library."""
from agent_pages import publish
from curation import derive, validate_curation, QUESTIONS, observations

import datetime
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"id", "version", "name", "type", "tags", "behavior", "setup", "evidence", "limitation", "links"}
LINKS = {"Paper", "Code", "Weights", "Evaluation", "Dataset", "Project", "Independent replication"}


def validate(card):
    # v1.0 cards have no added date. v1.1 cards require one.
    fields = {"1.0": FIELDS, "1.1": FIELDS | {"added"}, "2.0": FIELDS | {"added","curation"}}.get(card.get("version"))
    if fields is None or set(card) != fields:
        raise ValueError("Expected the exact v1.0, v1.1 or v2.0 fields")
    if "added" in card:
        try:
            datetime.date.fromisoformat(card["added"])
        except (TypeError, ValueError):
            raise ValueError("Added date must be YYYY-MM-DD") from None
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", card["added"]):
            raise ValueError("Added date must be YYYY-MM-DD")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", card["id"]) or len(card["id"]) > 100:
        raise ValueError("Invalid organism id")
    if card["type"] not in ("LLM", "Swarm"):
        raise ValueError("Unknown organism type")
    prose = [card[k] for k in ("name", "behavior", "setup", "evidence", "limitation")]
    if not all(isinstance(s, str) and s.strip() for s in prose) or sum(len(s.split()) for s in prose) > 200:
        raise ValueError("Card needs all four sections within 200 words")
    if not isinstance(card["tags"], list) or not 1 <= len(card["tags"]) <= 6 or not all(isinstance(t, str) and 0 < len(t) <= 50 for t in card["tags"]):
        raise ValueError("Expected one to six topic tags")
    links = card["links"]
    if "Paper" not in links or set(links) - LINKS:
        raise ValueError("Invalid resource labels or missing paper")
    for url in links.values():
        p = urlsplit(url)
        if p.scheme != "https" or not p.hostname or p.username or p.password or any(c.isspace() for c in url):
            raise ValueError("Expected public HTTPS links")

    if "curation" in card:
        validate_curation(card)


def catalog():
    cards = []
    for path in sorted((ROOT / "cards").glob("*.json")):
        card = json.loads(path.read_text())
        validate(card)
        if path.stem != card["id"]:
            raise ValueError(f"Card ID must match {path}")
        cards.append(card)
    return cards


def check_topics(cards):
    """Check topics.json, which maps fine-grained card tags to the higher-level topics the site shows.

    Cards keep their fine-grained tags. An unmapped tag is a warning, not an error, so a
    discovery proposal with a new tag still builds. The site lists such cards under "Other".
    """
    topics = json.loads((ROOT / "topics.json").read_text())
    names = [group["name"] for group in topics["groups"]]
    if len(set(names)) != len(names) or "Other" in names:
        raise ValueError("topics.json needs unique group names, and none named Other")
    mapped = {tag for group in topics["groups"] for tag in group["tags"]} | set(topics["unlisted"])
    used = {tag for card in cards for tag in card["tags"]}
    for group in topics["groups"]:
        if not group["tags"] or not group["summary"].strip():
            raise ValueError(f"topics.json group {group['name']} needs a summary and tags")
    if mapped - used:
        raise ValueError(f"topics.json names tags no card uses: {sorted(mapped - used)}")
    if used - mapped:
        print(f"Warning: add these tags to topics.json: {sorted(used - mapped)}")


def pack(cards):
    """Store the catalog by column, with repeated prose and tags held once.

    Variants in a family share most of their text, so this halves the file the
    browser has to parse. app.js rebuilds the card objects in unpack().
    """
    strings = {}

    def index(text):
        return strings.setdefault(text, len(strings))

    labels = sorted(LINKS)
    packed = {
        "id": [card["id"] for card in cards],
        "name": [card["name"] for card in cards],
        "questions": {k:q for k,(q,_) in QUESTIONS.items()},
        "curation": [index(json.dumps(c.get("curation") or derive(c),sort_keys=True)) for c in cards],
        "swarm": [i for i, card in enumerate(cards) if card["type"] == "Swarm"],
        "added": [card.get("added", "") for card in cards],
        "tags": [[index(tag) for tag in card["tags"]] for card in cards],
        "text": [[index(card[field]) for field in ("behavior", "setup", "evidence", "limitation")] for card in cards],
        "links": [[part for label, url in card["links"].items() for part in (labels.index(label), url)] for card in cards],
    }
    return {"labels": labels, "strings": list(strings), **packed}


if __name__ == "__main__":
    cards = catalog()
    out = ROOT / "_site"
    out.mkdir(exist_ok=True)
    check_topics(cards)
    popularity = json.loads((ROOT / "popularity.json").read_text())
    unknown = set(popularity["organisms"]) - {card["id"] for card in cards}
    if unknown:
        raise ValueError(f"popularity.json names unknown organisms: {sorted(unknown)}")
    families = json.loads((ROOT / "families.json").read_text())
    members = {}
    for family in families:
        group = []
        for card in cards:
            matches = (card["id"].startswith(family["prefix"]) if "prefix" in family
                       else card["links"]["Paper"] == family["paper"])
            if matches:
                if card["id"] in members:
                    raise ValueError(f"Overlapping families for {card['id']}")
                members[card["id"]] = family["name"]
                group.append(card["id"])
        if not group:
            raise ValueError(f"No cards in {family['name']}")
        family["members"] = group
    inventory = json.loads((ROOT/"research/inventory.json").read_text())
    for c in cards:
        c["curation"] = dict(c.get("curation") or derive(c))
        observations(c,inventory)
    publish(out, cards, families)
    shutil.copytree(ROOT / "agents", out / "agents", dirs_exist_ok=True)
    shutil.copy(ROOT / "llms.txt", out / "llms.txt")
    (out / "family-index.json").write_text(json.dumps(families, ensure_ascii=False))
    for name in ("index.html", "catalog.html", "about.html", "style.css", "app.js", "popularity.json", "topics.json"):
        shutil.copy(ROOT / name, out / name)
    shutil.copytree(ROOT / "assets", out / "assets", dirs_exist_ok=True)
    (out / "catalog.json").write_text(json.dumps(pack(cards), ensure_ascii=False, separators=(",", ":")))
    print(f"Built {len(cards)} validated cards")
