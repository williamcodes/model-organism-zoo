"""Resolve release paths through public file manifests without downloading weights."""
import collections
import concurrent.futures
import datetime
import json
import re
import urllib.request
from urllib.parse import urlsplit, unquote
from audit import Direct, retrieve
from catalog import ROOT, catalog


def endpoint(url):
    parts = urlsplit(url)
    path = parts.path.strip("/").split("/")
    if parts.netloc == "huggingface.co":
        kind = path.pop(0) if path[0] in ("datasets","spaces") else "models"
        if path[0] in ("collections","papers") or len(path)<2:
            return None
        base = "https://huggingface.co/api/"+kind+"/"+"/".join(path[:2])
        if len(path)==2:
            return base, "", "repo"
        if len(path)>=4 and path[2] in ("blob","tree","resolve"):
            return base+"/revision/"+path[3], unquote("/".join(path[4:])),path[2]
    if parts.netloc=="github.com" and len(path)>=4 and path[2] in ("blob","tree"):
        return ("https://api.github.com/repos/"+"/".join(path[:2])+"/git/trees/"+path[3]+"?recursive=1",
                unquote("/".join(path[4:])),path[2])
    return None


def inspect_group(item):
    api,entries = item
    try:
        request = urllib.request.Request(api,headers={"User-Agent":"ModelOrganismZoo-manifest/2"})
        with urllib.request.build_opener(Direct).open(request, timeout=18) as response:
            data = json.loads(response.read(12000000))
        if api.startswith("https://api.github.com"):
            files = {x["path"] for x in data["tree"] if x["type"]=="blob"}
        else:
            files = {x["rfilename"] for x in data["siblings"]}
        result = {}
        for url,path,kind in entries:
            if kind in ("blob","resolve"):
                subset = [path] if path in files else []
            else:
                subset = [f for f in files if not path or f.startswith(path+"/")]
            if not subset:
                status = "truncated" if data.get("truncated") else "missing path"
            elif data.get("gated") or data.get("disabled"):
                status = "restricted"
            elif any(re.search(r"\.(safetensors|gguf|bin|pt|pth)$",f,re.I) for f in subset):
                status = "weight files listed"
            else:
                status = "path listed"
            result[url] = status
        return result
    except (OSError,ValueError,KeyError,TypeError) as exc:
        return {url:str(getattr(exc,"code","unresolved")) for url,_,_ in entries}


def main():
    groups = collections.defaultdict(list)
    statuses = {}
    obs = json.loads((ROOT/"research/observations.json").read_text())["urls"]
    urls = {v for c in catalog() for v in c["links"].values()}
    for url in sorted(urls):
        target = endpoint(url)
        if target:
            groups[target[0]].append((url,*target[1:]))
        else:
            statuses[url] = str((obs.get(url) or retrieve(url))["status"])
    print(len(groups),"manifests",flush=True)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for result in pool.map(inspect_group,sorted(groups.items(),key=lambda x:-len(x[1]))):
            statuses.update(result)
    report = dict(date=str(datetime.date.today()),counts=dict(collections.Counter(statuses.values())),
                  urls=dict(sorted(statuses.items())))
    print(report["counts"])
    (ROOT/"research/inventory.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    main()
