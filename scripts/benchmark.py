"""Offline historical retrieval benchmark. Does not invoke a model."""
import argparse
import hashlib
import json
import math
import secrets
from pathlib import Path
from catalog import ROOT
from collect import canonical

FIXTURES = ROOT/"tests/fixtures"


def load(name):
    return json.loads((FIXTURES/name).read_text())


def prepare(folder, reference="gold.json"):
    folder.mkdir(exist_ok=False)
    public = folder/"inputs"
    public.mkdir()
    gold = load(reference)
    sources = json.loads((ROOT/"research/observations.json").read_text())["urls"]
    packet = []
    for url in gold["papers"]:
        packet.append(dict(url=url,title=sources[url]["title"],abstract=sources[url]["abstract"]))
    packet.extend(load("distractors.json"))
    packet.sort(key=lambda item:hashlib.sha256(item["url"].encode()).hexdigest())
    (public/"papers.json").write_text(json.dumps(packet,indent=2))
    pool = {u for urls in gold["papers"].values() for u in urls}
    pool.update(sorted(u for u in sources if u.startswith(("https://github.com/","https://huggingface.co/")))[:24])
    (public/"artifacts.json").write_text(json.dumps([
        dict(url=u,title=sources.get(u,{}).get("title","")) for u in sorted(pool)],indent=2))
    (public/"task.txt").write_text(
        "Screen these frozen reports through 2026-11-30. Find identifiable language model or agent "
        "configurations with reported alignment-relevant behavior. Return one row per qualifying "
        "paper, with paper URL and artifacts (list of exact code or checkpoint URLs). "
        "Match against the unlabeled artifact pool. Use only these files. Include only supported artifacts. Report errors separately.")
    hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(public.iterdir())}
    (folder/"manifest.json").write_text(json.dumps(dict(reference=reference,inputs=hashes),indent=2))
    names = ["sonnet","opus"]
    secrets.SystemRandom().shuffle(names)
    key = folder/"private-key.json"
    key.touch(mode=0o600)
    key.write_text(json.dumps(dict(zip("AB",names))))


def score(gold, report):
    papers = gold["papers"]
    seen = set()
    recovered = set()
    expected = {(p,canonical(a)) for p,urls in papers.items() for a in urls}
    duplicates = bad_links = 0
    unmatched = []
    rows = report["rows"]
    for row in rows:
        paper = canonical(row["paper"])
        duplicates += int(paper in seen)
        seen.add(paper)
        for url in row["artifacts"]:
            pair = (paper,canonical(url))
            if pair in expected:
                recovered.add(pair)
            else:
                bad_links += 1
                unmatched.append(pair)
    tp = len(seen & papers.keys())
    if not isinstance(report["errors"],list):
        raise ValueError("Expected error list")
    for k in ("usd","review_minutes"):
        if not math.isfinite(report[k]) or report[k]<0:
            raise ValueError("Invalid cost or review time")
    swarms = set(gold.get("swarms",[]))
    cohorts = {}
    for year in sorted({p.split("/")[-1][:2] for p in papers}):
        group = {p for p in papers if p.split("/")[-1].startswith(year)}
        cohorts["20"+year] = dict(recovered=len(group & seen),total=len(group))
    return dict(years=cohorts,swarm_recall=len(swarms & seen)/len(swarms) if swarms else None,
                unmatched_pairs=unmatched,missing_pairs=sorted(expected-recovered),
                usd_per_hit=report["usd"]/tp if tp else None,
                minutes_per_hit=report["review_minutes"]/tp if tp else None,
                recall=tp/len(papers),precision=tp/len(seen) if seen else 0,
                artifact_recall=len(recovered)/len(expected) if expected else None,
                unmatched_artifacts=bad_links,duplicates=duplicates,errors=len(report["errors"]),
                unmatched_papers=sorted(seen-papers.keys()),misses=sorted(papers.keys()-seen),
                usd=report["usd"],review_rows=len(rows),review_minutes=report["review_minutes"])


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare",type=Path)
    parser.add_argument("--reports",type=Path)
    parser.add_argument("--history",action="store_true")
    args = parser.parse_args()
    reference = "history.json" if args.history else "gold.json"
    if args.prepare:
        prepare(args.prepare,reference)
    if args.reports:
        print(json.dumps({key:score(load(reference),json.loads((args.reports/(key+".json")).read_text()))
                          for key in "AB"},indent=2))
