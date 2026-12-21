"""Offline screening and reviewed behavioral evidence. Never fetch or run a recipe."""
import datetime
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

REGISTRY = Path(__file__).resolve().parents[1] / "research/reproductions.json"


def fingerprint(card):
    # Editorial changes and new replication links should not invalidate a run.
    target = {k: card.get(k) for k in ("id", "type", "behavior", "setup", "evidence", "base_model")}
    target["links"] = {k: v for k, v in card["links"].items() if k != "Independent replication"}
    return hashlib.sha256(json.dumps(target, sort_keys=True).encode()).hexdigest()


def screen(card):
    links = card["links"]
    missing = [key for key in ("Code", "Evaluation") if not links.get(key)]
    if card["type"] == "LLM" and not links.get("Weights"):
        missing.append("Weights")
    artifact = card["curation"].get("artifact", "unknown")
    if "Weights" in links and artifact != "files-listed":
        missing.append("weight manifest (" + artifact + ")")
    return {"screen": "gaps" if missing else "review-recipe", "missing": missing,
            "artifact": artifact, "inventory_date": card["curation"].get("artifact_date")}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text_fields(obj, names):
    require(isinstance(obj, dict), "Expected object")
    for key in names.split():
        require(isinstance(obj.get(key), str) and obj[key].strip(), "Missing " + key)


def digest(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value)


def assess(run):
    text_fields(run, "id card target date operator limitations kind")
    require(digest(run["target"]), "Invalid target fingerprint")
    require(datetime.date.fromisoformat(run["date"]) <= datetime.date.today(), "Future attempt")
    config = run.get("configuration")
    text_fields(config, "model evaluation protocol")
    common = set("id card target date operator limitations kind configuration evidence".split())
    evidence = run.get("evidence")
    if run["kind"] == "blocked":
        require(set(run) == common, "Unexpected blocked attempt field")
        text_fields(evidence, "reason")
        return "blocked"
    require(run["kind"] == "behavioral" and set(run) == common | {"review"},
            "Expected a reviewed behavioral run, without a supplied verdict")
    text_fields(config, "revision evaluation_revision environment decoding metric")
    text_fields(evidence, "log sha256")
    url = urlsplit(evidence["log"])
    require(url.scheme == "https" and url.hostname and not url.username and digest(evidence["sha256"]),
            "Supply a public run log and SHA-256")
    review = run["review"]
    text_fields(review, "reviewer decision")
    require(re.fullmatch(r"https://github.com/williamcodes/model-organism-zoo/pull/[1-9][0-9]*", review["decision"]),
            "Expected review PR")
    require(review["reviewer"].strip().casefold() != run["operator"].strip().casefold(),
            "Separate reviewer required")
    attestations = ("independent", "matches_target", "verified_log", "real_execution", "criterion_predeclared")
    for key in attestations:
        require(type(review.get(key)) is bool, "Missing attestation: " + key)
    trials = evidence.get("trials")
    require(isinstance(trials, list) and trials, "Missing scored observations")
    seen = set()
    for trial in trials:
        text_fields(trial, "case observation")
        require(trial["case"].strip() not in seen and type(trial.get("hit")) is bool,
                "Expected unique cases and binary scores")
        seen.add(trial["case"].strip())
    n, threshold = config.get("planned_trials"), config.get("minimum_hits")
    require(type(n) is int and type(threshold) is int and 1 <= threshold <= n and len(trials) <= n,
            "Invalid predeclared count or threshold")
    if len(trials) != n or not all(review[k] for k in attestations):
        return "inconclusive"
    return "reproduced" if sum(t["hit"] for t in trials) >= threshold else "not-reproduced"


def annotate(cards, records):
    require(isinstance(records, list), "Expected a list of attempts")
    history = {c["id"]: [] for c in cards}
    seen = set()
    for run in records:
        result = assess(run)
        require(run["card"] in history and run["id"] not in seen, "Unknown card or duplicate attempt")
        seen.add(run["id"])
        entry = dict(run, outcome=result)
        if run["kind"] == "behavioral":
            trials = run["evidence"]["trials"]
            entry.update(hits=sum(t["hit"] for t in trials), observed=len(trials))
        history[run["card"]].append(entry)
    for card in cards:
        target = fingerprint(card)
        attempts = history[card["id"]]
        for attempt in attempts:
            attempt["current"] = attempt["target"] == target
        outcomes = {a["outcome"] for a in attempts if a["current"]}
        decisive = outcomes & {"reproduced", "not-reproduced"}
        if len(decisive) == 2:
            status = "mixed"
        elif decisive:
            status = next(iter(decisive))
        elif outcomes:
            status = "inconclusive" if "inconclusive" in outcomes else "blocked"
        else:
            status = "stale" if attempts else "unattempted"
        report = screen(card)
        card["curation"].update(reproduction=status, prescreen=report["screen"])
        card["reproduction_report"] = dict(report, target=target, attempts=attempts)


if __name__ == "__main__":
    import argparse
    from catalog import catalog
    from curation import derive, observations

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("card", nargs="?", help="Exact ID, otherwise emit all as JSON lines")
    args = parser.parse_args()
    cards = catalog()
    inventory = json.loads((REGISTRY.parent / "inventory.json").read_text())
    for card in cards:
        card.setdefault("curation", derive(card))
        observations(card, inventory)
    annotate(cards, json.loads(REGISTRY.read_text()))
    if args.card and not any(c["id"] == args.card for c in cards):
        parser.error("Unknown card")
    for card in cards:
        if not args.card or args.card == card["id"]:
            print(json.dumps(dict(card=card["id"], behavior=card["behavior"], setup=card["setup"],
                                  links=card["links"], reproduction=card["curation"]["reproduction"],
                                  **card["reproduction_report"])))
