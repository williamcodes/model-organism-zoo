"""Produce claim-level review pointers. Text similarity does not verify entailment."""
import argparse
import collections
import hashlib
import html
import json
import re
import time
import urllib.request
from pathlib import Path
from audit import Direct, words, hosts
from catalog import ROOT, catalog


def context(paper, cache, refresh):
    if not paper.startswith("https://arxiv.org/abs/"):
        from urllib.parse import urlsplit
        from evidence_check import visible
        if urlsplit(paper).netloc not in hosts:
            return ""
        path = cache/("zoo-page-"+hashlib.sha256(paper.encode()).hexdigest())
        if refresh:
            url = "https://api.osf.io/v2/nodes/rfymg/" if paper=="https://doi.org/10.17605/osf.io/rfymg" else paper
            try:
                request = urllib.request.Request(url,headers={"User-Agent":"ModelOrganismZoo-public-link-audit/2"})
                with urllib.request.build_opener(Direct).open(request,timeout=12) as response:
                    body = response.read(3000000).decode()
                text = json.loads(body)["data"]["attributes"]["description"] if url!=paper else visible(body)
                if len(text)>300:
                    path.write_text(text)
            except (OSError,ValueError,KeyError):
                return ""
        return path.read_text() if path.exists() else ""
    number = paper.split("/")[-1]
    if not re.fullmatch(r"\d{4}\.\d+",number):
        return ""
    path = cache/("zoo-paper-"+number)
    if refresh:
        request = urllib.request.Request("https://arxiv.org/html/"+number+"v1",
                                         headers={"User-Agent":"ModelOrganismZoo-public-link-audit/2"})
        time.sleep(1)
        try:
            with urllib.request.build_opener(Direct).open(request,timeout=12) as response:
                body = response.read(9000000).decode()
            text = " ".join(html.unescape(re.sub("<[^>]*>"," ",body)).split())
            if len(text)>3000:
                path.write_text(text)
        except (OSError,ValueError):
            return ""
    return path.read_text() if path.exists() else ""


def screen(rows, text):
    sentences = [(s,words(s)) for s in re.split(r"(?<=[.?!]) ",text) if len(s)>30]
    rates = set(re.findall(r"\b\d+(?:\.\d+)?%",text.replace(" %","%")))
    seen = collections.Counter(c["evidence"] for c in rows)
    results = []
    for claim,count in seen.items():
        tokens = words(claim)
        best, excerpt = max(((len(tokens & w),s) for s,w in sentences),default=(0,""))
        example = next(c["id"] for c in rows if c["evidence"]==claim)
        results.append(dict(example=example,count=count,claim_hash=hashlib.sha256(claim.encode()).hexdigest()[:16],
                            matching_terms=best,terms=len(tokens),excerpt=excerpt[:170] if best>=2 else "",
                            missing_rates=sorted(set(re.findall(r"\b\d+(?:\.\d+)?%",claim))-rates)))
    return results


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    parser.add_argument("--refresh",action="store_true")
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True,parents=True)
    source = json.loads((ROOT/"research/observations.json").read_text())["urls"]
    by_paper = collections.defaultdict(list)
    for card in catalog():
        by_paper[card["links"]["Paper"]].append(card)
    report = {}
    for paper,rows in by_paper.items():
        text = context(paper,args.cache,args.refresh)
        scope = ("arXiv HTML v1" if "arxiv.org/" in paper else "public page or OSF description") if text else "abstract" if source.get(paper,{}).get("abstract") else "manual"
        report[paper] = dict(scope=scope,claims=screen(rows,text or source.get(paper,{}).get("abstract","")))
    (ROOT/"research/claims.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(collections.Counter(x["scope"] for x in report.values()))
