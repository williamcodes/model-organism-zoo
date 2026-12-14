"""Audit the built snapshot. Public retrieval is explicit and restricted to known hosts."""
import argparse
import collections
import concurrent.futures
import datetime
import html
import json
import re
import urllib.request
from urllib.parse import urlsplit
from catalog import ROOT

research = ROOT / "research"
hosts = set("arxiv.org aclanthology.org alignment.anthropic.com www.anthropic.com doi.org github.com huggingface.co www.lesswrong.com osf.io sandbagging-demo.far.ai redwoodresearch.github.io".split())


class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def retrieve(url):
    if urlsplit(url).hostname not in hosts:
        return {"status": "outside sample hosts"}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "ModelOrganismZoo-public-link-audit/2"})
        with urllib.request.build_opener(Direct).open(request, timeout=12) as response:
            body = response.read(600000).decode(errors="replace")
            def extract(pattern):
                m = re.search(pattern, body, re.S | re.I)
                return " ".join(html.unescape(re.sub("<[^>]+>", " ", m[1])).split()) if m else ""
            title = extract(r"<title[^>]*>(.*?)</title>")
            abstract = extract(r'<blockquote[^>]*class="abstract[^>]*>(.*?)</blockquote>')
            return {"status": response.status, "title": title[:220], "abstract": abstract[:4000]}
    except OSError as exc:
        return {"status": getattr(exc, "code", "unavailable")}


def words(s):
    return set(re.findall(r"[a-z]{5,}", s.lower())) - set("model models these which their results training".split())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    data = json.loads((ROOT / "_site/api/v1/catalog.json").read_text())
    topics = json.loads((ROOT / "topics.json").read_text())
    mapped = {t for g in topics["groups"] for t in g["tags"]}
    sources = collections.defaultdict(list)
    weights = collections.defaultdict(list)
    names = collections.defaultdict(list)
    samples = {}
    for c in data["cards"]:
        paper = c["links"]["Paper"]
        sources[paper].append(c)
        names[c["name"].casefold()].append(c["id"])
        for label, url in c["links"].items():
            samples.setdefault((paper, label), url)
            if label == "Weights":
                weights[url.rstrip("/")].append(c["id"])
    path = research / "observations.json"
    if args.refresh:
        urls = sorted(set(samples.values()))
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            observations = dict(zip(urls, pool.map(retrieve, urls)))
        path.write_text(json.dumps(dict(date=str(datetime.date.today()), urls=observations), indent=2)+"\n")
    obs = json.loads(path.read_text())["urls"]
    queue = []
    for paper, cards in sources.items():
        source = obs.get(paper, {})
        flags = collections.defaultdict(list)
        groups = sorted({c["family"] or "ungrouped" for c in cards})
        if len(groups) > 1 or (len(cards)>1 and "ungrouped" in groups):
            flags["check grouping"] = groups
        for label in sorted({k for c in cards for k in c["links"]}):
            url = samples[paper, label]
            if obs.get(url, {}).get("status") != 200:
                flags["unresolved sample"].append(label)
        rates = set()
        for c in cards:
            rates.update(re.findall(r"\b\d+(?:\.\d+)?%", c["evidence"]))
            checks = {
                "no mapped topic": not mapped.intersection(c["tags"]),
                "shared weights": len(weights.get(c["links"].get("Weights","").rstrip("/"), []))>1,
                "repeated name": len(names[c["name"].casefold()])>1,
                "replication claim": "Independent replication" in c["links"],
                "check inclusion": not re.search(r"train|prompt|fine.tun|agent|model|adapt|steer|learn", c["setup"], re.I),
                "swarm without code": c["type"]=="Swarm" and "Code" not in c["links"],
                "low abstract overlap": source.get("abstract") and len(words(source["abstract"]) & words(c["behavior"]+" "+c["evidence"]))<2,
            }
            for key, hit in checks.items():
                if hit:
                    flags[key].append(c["id"])
        priority = 1 if not source.get("title") or set(flags)&{"shared weights","replication claim","check inclusion"} else 2 if flags else 3
        absent = sorted(rates - set(re.findall(r"\b\d+(?:\.\d+)?%", source.get("abstract",""))))
        queue.append(dict(priority=priority, distinct_claims=len({c["evidence"] for c in cards}),
                          rates_to_check_in_full_text=len(absent), example_rates=absent[:4], paper=paper, count=len(cards), groups=groups, flags=flags,
                          example=cards[0]["id"], claim=cards[0]["evidence"]))
    families = {}
    for key, group in data["families"].items():
        rows = [c for c in data["cards"] if c["family"]==key]
        families[key] = dict(count=len(rows), sources=sorted({c["links"]["Paper"] for c in rows}),
                             types=sorted({c["type"] for c in rows}), rationale=group["summary"],
                             common_tags=sorted(set.intersection(*(set(c["tags"]) for c in rows))))
    result = dict(queue=sorted(queue,key=lambda x:(x["priority"],-x["count"],x["paper"])), families=families,
                  duplicate_weights={u:v for u,v in weights.items() if len(v)>1})
    (research/"audit.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
