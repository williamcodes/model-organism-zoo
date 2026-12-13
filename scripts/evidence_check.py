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


def review(cards, known, sources, citations, read=get):
    problems = critique(cards,known,{canonical(u) for u in sources})
    for card in cards:
        problems.extend(card["id"]+" "+issue for issue in inspect(card,citations.get(card["id"]),read))
    return problems


if __name__=="__main__":
    temp = Path(os.environ["RUNNER_TEMP"])
    cards = [json.loads(p.read_text()) for p in sorted((temp/"proposals").glob("*.json"))]
    pending = json.loads((temp/"pending.json").read_text())
    sources = json.loads((temp/"consulted.txt").read_text())
    citations = json.loads((temp/"citations.json").read_text())
    issues = review(cards,catalog()+pending,sources,citations)
    ledger = temp/"ledger/state.json"
    state = json.loads(ledger.read_text())
    state["runs"][-1]["critique"] = dict(ids=[c["id"] for c in cards],issues=issues)
    ledger.write_text(json.dumps(state,ensure_ascii=False)+"\n")
    (temp/"critique.json").write_text(json.dumps(issues))
    if issues:
        raise ValueError("Hold batch for manual inspection: "+str(issues))
