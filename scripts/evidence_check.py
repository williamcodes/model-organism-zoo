"""Read-only second pass over discovery proposals. Never execute fetched material."""
import html
import json
import os
import re
from pathlib import Path
from audit import words
from collect import canonical, get
from guard import critique
from catalog import catalog


def visible(body):
    body = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', body, flags=re.S|re.I)
    return " ".join(html.unescape(re.sub("<[^>]*>", " ", body)).split()).casefold()


def inspect(card, citation, read=get):
    issues = []
    if not isinstance(citation,dict) or not isinstance(citation.get("locator"),str) or not citation["locator"].strip():
        return ["missing claim locator"]
    excerpt = citation.get("excerpt","")
    if not isinstance(excerpt,str) or not 25 <= len(excerpt) <= 300:
        return ["expected short verbatim evidence"]
    paper = canonical(card["links"]["Paper"])
    try:
        body = visible(read(paper))
        if visible(excerpt) not in body or len(visible(excerpt))<25:
            issues.append("excerpt absent from primary page")
        if len(words(body) & words(card["behavior"]+" "+card["evidence"])) < 2:
            issues.append("weak primary evidence overlap")
        rates = set(re.findall(r'\b\d+(?:\.\d+)?%',card["evidence"]))
        if rates - set(re.findall(r'\b\d+(?:\.\d+)?%',body)):
            issues.append("percentage missing from primary page")
    except (OSError,ValueError):
        issues.append("primary page unavailable for independent check")
    for label,url in card["links"].items():
        if label=="Paper":
            continue
        try:
            if not read(url).strip():
                issues.append(label+" empty")
        except (OSError,ValueError):
            issues.append(label+" requires manual link check")
    return issues


def pick(citations, paper):
    """The agent may cite several passages. Check the first one it took from the primary page."""
    if not isinstance(citations,list):
        return citations
    own = [c for c in citations if isinstance(c,dict) and canonical(str(c.get("url","")))==canonical(paper)]
    return (own or citations or [None])[0]


def review(cards, known, sources, citations, read=get):
    """Return the clean cards, and the problems of each held card by ID."""
    clean, held = [], {}
    consulted = {canonical(u) for u in sources}
    for card in cards:
        problems = critique([card],known+clean,consulted)
        problems.extend(card["id"]+" "+issue for issue in inspect(card,pick(citations.get(card["id"]),card["links"]["Paper"]),read))
        if problems:
            held[card["id"]] = problems
        else:
            clean.append(card)
    return clean, held


if __name__=="__main__":
    temp = Path(os.environ["RUNNER_TEMP"])
    cards = [json.loads(p.read_text()) for p in sorted((temp/"proposals").glob("*.json"))]
    pending = json.loads((temp/"pending.json").read_text())
    sources = json.loads((temp/"consulted.txt").read_text())
    citations = json.loads((temp/"citations.json").read_text())
    clean, held = review(cards,catalog()+pending,sources,citations)
    issues = [issue for problems in held.values() for issue in problems]
    ledger = temp/"ledger/state.json"
    state = json.loads(ledger.read_text())
    state["runs"][-1]["critique"] = dict(ids=[c["id"] for c in cards],issues=issues)
    ledger.write_text(json.dumps(state,ensure_ascii=False)+"\n")
    (temp/"critique.json").write_text(json.dumps(issues))
    # A held card leaves the batch, so only checked cards reach the pull request.
    (temp/"held").mkdir()
    for key in held:
        (temp/"proposals"/(key+".json")).rename(temp/"held"/(key+".json"))
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:
        print(f"count={len(clean)}",file=f)
    print("Passed",[c["id"] for c in clean],"Held",issues)
    if held and not clean:
        raise ValueError("Every card needs manual inspection: "+str(issues))
