"""Replayable, bounded public metadata collection. Never execute fetched content."""
import argparse
import datetime as dt
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlsplit
from catalog import catalog
from audit import Direct

TERMS = ("emergent misalignment", "alignment faking", "model organism", "reward hacking",
         "agent collusion", "multi-agent coordination", "swarm misalignment")
RELATED = re.compile(r"misalign|collu|decept|schem|sandbagg|alignment fak|model.organism|reward.hack|swarm|multi.agent coordination", re.I)
ARTIFACT = re.compile(r'https://(?:github\.com|huggingface\.co)/[\w.-]+/[\w./-]+')
HOSTS = {"export.arxiv.org","huggingface.co","api.github.com","alignment.anthropic.com",
         "www.lesswrong.com","www.anthropic.com","openai.com","github.com","arxiv.org"}


def canonical(url):
    match = re.fullmatch(r'https?://(?:www\.)?(?:arxiv.org/(?:pdf|abs)|huggingface.co/papers)/(\d{4}\.\d+)(?:v\d+)?(?:\.pdf)?', url.rstrip("/"))
    if match:
        return "https://arxiv.org/abs/"+match[1]
    if url.startswith("https://github.com/"):
        return url.rstrip("/").removesuffix(".git")
    return url.rstrip("/")


def get(url):
    if urlsplit(url).netloc not in HOSTS or not url.startswith("https://"):
        raise ValueError("outside metadata hosts")
    request = urllib.request.Request(url,headers={"User-Agent":"ModelOrganismZoo-collector/2"})
    with urllib.request.build_opener(Direct).open(request, timeout=10) as response:
        body = response.read(4000001)
        if len(body)>4000000:
            raise ValueError("response too large")
        return body.decode()


def feeds(day):
    yield "hf-papers", "https://huggingface.co/api/daily_papers?date="+day
    yield "lab", "https://www.anthropic.com/research"
    yield "lab-rss", "https://openai.com/news/rss.xml"
    yield "community", "https://www.lesswrong.com/feed.xml?view=curated"
    query = " OR ".join('all:"'+term+'"' for term in TERMS)
    end = dt.date.fromisoformat(day)
    start = end-dt.timedelta(days=9)
    query = f"({query}) AND submittedDate:[{start:%Y%m%d}0000 TO {end:%Y%m%d}2359]"
    yield "arxiv", "https://export.arxiv.org/api/query?"+urlencode(dict(search_query=query,max_results=60,sortBy="submittedDate",sortOrder="descending"))
    for term in TERMS:
        yield "hf-model", "https://huggingface.co/api/models?"+urlencode(dict(search=term.replace(" ","-"),limit=50,sort="lastModified",direction=-1))
    for term in ("llm collusion","emergent misalignment","alignment faking","swarm misalignment"):
        yield "github", "https://api.github.com/search/repositories?"+urlencode(dict(q=term,sort="updated",per_page=30))


def parse(kind, raw):
    if kind == "arxiv":
        for e in ET.fromstring(raw).findall("{*}entry"):
            yield e.findtext("{*}id"), e.findtext("{*}title"), e.findtext("{*}summary","")
    elif kind in ("community","lab-rss"):
        for item in ET.fromstring(raw).iter("item"):
            yield item.findtext("link"), item.findtext("title"), item.findtext("description","")
    elif kind == "lab":
        for href, body in re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', raw, re.S):
            yield urljoin("https://www.anthropic.com/",href), html.unescape(re.sub("<[^>]*>", " ",body)), ""
    else:
        data = json.loads(raw)
        if kind == "github":
            for x in data["items"]:
                yield x["html_url"], x["full_name"], x["description"] or ""
        elif kind == "hf-model":
            for x in data:
                yield "https://huggingface.co/"+x["id"], x["id"], " ".join(x.get("tags",[]))
        else:
            for x in data:
                p = x["paper"]
                yield "https://arxiv.org/abs/"+p["id"], p["title"], p.get("summary","")


def links(body):
    return sorted({canonical(x.rstrip(".")) for x in ARTIFACT.findall(body)
                   if not re.search(r"/(open-source|papers|topics|docs|features|orgs|settings|marketplace|resources|enterprise|sponsors|solutions|security|collections)/",x)})


def collect(state, day, published, pending, read=get, follow=12):
    artifact_budget = min(6,follow)
    known = {canonical(u):status for status, rows in [("published",published),("pending",pending)]
             for c in rows for u in c["links"].values()}
    records = state.setdefault("candidates",{})
    for c in published:
        key = canonical(c["links"]["Paper"])
        records.setdefault(key,dict(first=day,sources=["catalog"],artifacts=[],title=c["name"]))
    coverage = []
    state.setdefault("runs",[]).append(dict(day=day,coverage=coverage))
    for kind, url in feeds(day):
        log = dict(source=kind,url=url,status="incomplete",count=0)
        coverage.append(log)
        try:
            rows = sorted(parse(kind,read(url)))
            for raw,title,body in rows:
                key = canonical(raw)
                if not key.startswith("https://"):
                    continue
                log["count"] += 1
                c = records.setdefault(key,dict(first=day,sources=[],artifacts=[]))
                c.update(title=" ".join(title.split())[:180],last=day)
                c["sources"] = sorted(set(c["sources"]+[kind]))
                c["artifacts"] = sorted(set(c["artifacts"]+links(body)))
                if RELATED.search(title+" "+body[:800]):
                    c["relevant"] = True
            log["status"] = "bounded sample" if log["count"] else "empty or parser mismatch"
        except (OSError,ValueError,ET.ParseError,KeyError,TypeError,AttributeError) as exc:
            log["error"] = str(exc)[:120]
    for key,c in records.items():
        c["reason"] = known.get(key) or c.get("decision") or ("candidate" if c.get("relevant") else "no topic signal")
    # Rotate revisit requests, including previously published papers with new artifacts.
    # Reserve a quarter of the page budget for release revisits.
    eligible = sorted(records,key=lambda k:(records[k].get("checked",""),k))
    revisits = [k for k in eligible if records[k]["reason"]=="published"][:follow//4]
    order = revisits + [k for k in eligible if records[k]["reason"]=="candidate"]
    for key in order:
        c = records[key]
        if not follow or c["reason"] not in ("candidate","published") or urlsplit(key).netloc not in HOSTS:
            continue
        follow -= 1
        c["checked"] = day
        try:
            body = read(key)
            c["artifacts"] = sorted(u for u in set(c["artifacts"]+links(body))
                                    if not (u==key or u.startswith((key+"/",key+"."))))
            c["follow"] = "page retrieved"
        except (OSError,ValueError) as exc:
            c["follow"] = str(exc)[:120]
        c["unmatched"] = [u for u in c["artifacts"] if u not in known]
    # Inspect one additional hop without downloading model files.
    statuses = state.setdefault("artifact_checks",{})
    wanted = {u for c in records.values() for u in c.get("unmatched",[]) if u not in known}
    for url in sorted(wanted,key=lambda u:(statuses.get(u,{}).get("day",""),u))[:artifact_budget]:
        try:
            page = read(url)
            statuses[url] = dict(day=day,status="retrieved",links=links(page)[:5])
        except (OSError, ValueError) as exc:
            statuses[url] = dict(day=day,status=str(exc)[:120])
    for c in records.values():
        if "unmatched" in c:
            c["unmatched"] = [u for u in c["artifacts"] if u not in known]
    leads = shortlist(state)
    state["runs"][-1]["leads"] = leads
    for row in leads:
        records[row["url"]]["suggested"] = day
    return state


def shortlist(state):
    items = [(k,c) for k,c in state["candidates"].items() if c["reason"]=="candidate"
             or (c["reason"]=="published" and c.get("unmatched"))]
    cutoff = str(dt.date.fromisoformat(state["runs"][-1]["day"])-dt.timedelta(days=28))
    items = [(k,c) for k,c in items if c.get("screened_out","") < cutoff]
    items.sort(key=lambda row:(row[1].get("suggested",""),not row[1].get("unmatched"),not re.search("swarm|collu|agent",row[1]["title"],re.I),row[0]))
    return [dict(url=k,title=c["title"],status=c["reason"],links=c.get("unmatched",[])[:3]) for k,c in items[:15]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("state",type=Path)
    parser.add_argument("--day",default=str(dt.date.today()))
    parser.add_argument("--pending",type=Path)
    parser.add_argument("--follow",type=int,default=12)
    parser.add_argument("--days",type=int,default=1,help="Replay consecutive dates ending on --day")
    args = parser.parse_args()
    state = json.loads(args.state.read_text()) if args.state.exists() else {}
    pending = json.loads(args.pending.read_text()) if args.pending else []
    published = catalog()
    for offset in reversed(range(args.days)):
        day = dt.date.fromisoformat(args.day)-dt.timedelta(days=offset)
        collect(state,str(day),published,pending,follow=args.follow)
    args.state.write_text(json.dumps(state,indent=2,ensure_ascii=False)+"\n")
    for row in state["runs"][-1]["coverage"]:
        print(row["source"],row["status"],row["count"])
