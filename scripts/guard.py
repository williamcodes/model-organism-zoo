"""Preflight discovery and independently critique generated files."""
import base64
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from catalog import catalog, validate
from collect import canonical


def reserve(runs, run_id, limit):
    if run_id not in {r["id"] for r in runs} or any(r["run_attempt"]<1 for r in runs):
        raise ValueError("Incomplete workflow accounting")
    # Charge the full cap even for failed, skipped and manual runs.
    amount = 5 * sum(r["run_attempt"] for r in runs)
    if amount > limit:
        raise ValueError(f"Rolling 30-day reservations {amount} exceed limit {limit}")
    return amount


def gh(path):
    return json.loads(subprocess.check_output(["gh","api","--paginate","--slurp","repos/{owner}/{repo}/"+path]))


def preflight():
    if os.getenv("AGENT_TRIALS") == os.getenv("REGISTRY_TRIALS") == "true":
        raise ValueError("Only one trial suite per run")
    today = dt.datetime.now(dt.timezone.utc).date()
    since = today-dt.timedelta(days=30)
    pages = gh(f"actions/workflows/discover.yml/runs?created=>={since}&per_page=100")
    runs = [r for page in pages for r in page["workflow_runs"]]
    if len({r["id"] for r in runs}) != pages[0]["total_count"]:
        raise ValueError("Truncated workflow history")
    print("Reserved USD",reserve(runs,int(os.environ["GITHUB_RUN_ID"]),int(os.getenv("MAX_USD") or "155")))


def pending():
    rows = []
    for page in gh("pulls?state=open&per_page=100"):
        for pr in page:
            number = int(pr["number"])
            files = [f for batch in gh(f"pulls/{number}/files?per_page=100") for f in batch]
            if len(files)>=3000:
                raise ValueError("Incomplete PR diff")
            for f in files:
                if f["status"]=="removed" or not re.fullmatch(r"cards/[a-z0-9-]+\.json", f["filename"]):
                    continue
                blob = gh("git/blobs/"+f["sha"])[0]
                row = json.loads(base64.b64decode(blob["content"]))
                validate(row)
                rows.append(row)
    return rows


def critique(rows, known, consulted):
    ids = {c["id"] for c in known}
    names = {c["name"].casefold() for c in known}
    weights = {canonical(c["links"]["Weights"]) for c in known if "Weights" in c["links"]}
    setups = {(canonical(c["links"]["Paper"]),c["setup"].casefold()) for c in known if "Weights" not in c["links"]}
    issues = []
    for c in rows:
        validate(c)
        key = c["id"]
        paper = canonical(c["links"]["Paper"])
        weight = canonical(c["links"].get("Weights",""))
        setup = (paper,c["setup"].casefold())
        if key in ids or c["name"].casefold() in names or (weight in weights if weight else setup in setups):
            issues.append(key+" possible duplicate")
        if c.get("curation",{}).get("review","automated")!="automated" or "Independent replication" in c["links"]:
            issues.append(key+" requires a maintainer decision")
        if paper not in consulted:
            issues.append(key+" missing primary consultation")
        if len(c["limitation"].split())<5 or len(c["evidence"].split())<6:
            issues.append(key+" insufficient evidence or limitation")
        if c["type"]=="Swarm" and not re.search("agent|seller|buyer|participant|player|monitor", c["setup"], re.I):
            issues.append(key+" clarify swarm roles")
        ids.add(key)
        names.add(c["name"].casefold())
        if weight:
            weights.add(weight)
        else:
            setups.add(setup)
    return issues


if __name__=="__main__":
    temp = Path(os.environ["RUNNER_TEMP"])
    if sys.argv[1]=="budget":
        preflight()
    elif sys.argv[1]=="pending":
        (temp/"pending.json").write_text(json.dumps(pending()))
    elif sys.argv[1]=="critique":
        folder = temp/"proposals"
        cards = []
        for path in sorted(folder.glob("*.json")):
            card = json.loads(path.read_text())
            if path.name != card["id"]+".json":
                raise ValueError("ID mismatch")
            cards.append(card)
        consulted = {canonical(u) for u in json.loads((temp/"consulted.txt").read_text())}
        issues = critique(cards,catalog()+pending(),consulted)
        print("Automated critique",len(cards),"proposals",issues)
        if issues or not cards:
            raise ValueError("Hold for review")
    else:
        raise ValueError("Unknown check")
