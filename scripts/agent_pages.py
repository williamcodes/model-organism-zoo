"""Publish plain HTML and a versioned snapshot from the validated catalog."""
import json
from curation import comparison
import re
from html import escape
from urllib.parse import urlencode

SITE = "https://modelorganismzoo.com"


def link(path, label):
    return f'<a href="{escape(path, quote=True)}">{escape(label)}</a>'


def publish(out, cards, families):
    paths = []

    def page(path, title, description, content):
        target = out / path.strip("/") / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} | Model Organism Zoo</title>
<meta name="description" content="{escape(description, quote=True)}"><link rel="canonical" href="{SITE}{path}">
<link rel="icon" href="/assets/moz.png">
<link rel="stylesheet" href="/style.css"></head><body><main class="wrap"><nav aria-label="Main">
<a href="/">Model Organism Zoo</a> · <a href="/families/">Families</a> · <a href="/agents/">API and MCP</a></nav>
<h1>{escape(title)}</h1><p>{escape(description)}</p>{content}</main></body></html>""")
        paths.append(path)

    by_id = {card["id"]: card for card in cards}
    membership = {}
    directory = []
    groups = {}
    for family in families:
        slug = re.sub(r"[^a-z0-9]+", "-", family["name"].lower()).strip("-")
        if slug in groups:
            raise ValueError(f"Duplicate family slug {slug}")
        path = f"/families/{slug}/"
        family["path"] = path
        groups[slug] = {"total_records": len(family["members"]), "name": family["name"], "summary": family["summary"], "url": SITE + path}
        members = [by_id[i] for i in family["members"]]
        info = comparison(slug, members)
        family["comparison"] = groups[slug]["comparison"] = info
        papers = list(dict.fromkeys(c["links"]["Paper"] for c in members))
        content = "<h2>Primary papers</h2><ul>" + "".join(f"<li>{link(p, p)}</li>" for p in papers) + "</ul>"
        start_link = link("/organisms/" + info["start"] + "/", info["start"])
        content += f"<h2>Suggested starting point</h2><p>{start_link} · {info['rationale']}</p>"
        content += f"<p>{escape(info['example_evidence'])}</p><p>{escape(info['limitation'])}</p>"
        if info["contrast"]:
            other = link("/organisms/"+info["contrast"]+"/",info["contrast"])
            content += f"<p>Compare with {other} · {escape(info['contrast_setup'])}</p>"
        content += "<h2>Checkpoints and organism cards</h2>"
        content += link("/catalog.html?" + urlencode({"family": family["name"]}), f"Filter {len(members):,} variants")
        for c in members:
            membership[c["id"]] = slug
        page_size = 40
        for start in range(0, len(members), page_size):
            number = start // page_size + 1
            def section(n):
                return path if n == 1 else f"{path}page/{n}/"
            items = "".join("<li>" + link(f"/organisms/{c['id']}/", c["name"]) + "</li>"
                            for c in members[start:start + page_size])
            nav = []
            if number > 1:
                nav.append(link(section(number - 1), "Previous checkpoints"))
            if start + page_size < len(members):
                nav.append(link(section(number + 1), "More checkpoints"))
            title = family["name"] if number == 1 else f"{family['name']} checkpoints, page {number}"
            page(section(number), title, family["summary"], content + "<ul>" + items + "</ul>" + " · ".join(nav))
        directory.append(f"<li>{link(path, family['name'])} ({len(members):,}) · {escape(family['summary'])}</li>")
    page("/families/", "Organism families", "Browse related model organisms and checkpoints.", "<ul>" + "".join(directory) + "</ul>")
    for c in cards:
        content = ""
        if c["id"] in membership:
            family = groups[membership[c["id"]]]
            content += "<p>Family · " + link(family["url"], family["name"]) + "</p>"
        for field in ("setup", "evidence", "limitation"):
            content += f"<h2>{field.capitalize()}</h2><p>{escape(c[field])}</p>"
        report = c.get("reproduction_report")
        if report:
            content += "<h2>Independent behavioral reproduction</h2><p>" + escape(c["curation"]["reproduction"]) + "</p>"
            gaps = ", ".join(report["missing"]) or "none on the link checklist"
            content += "<p>Documentation or artifact gaps: " + escape(gaps) + ". This screen cannot establish behavior.</p>"
            for attempt in report["attempts"]:
                label = attempt["date"] + " · " + attempt["outcome"]
                if not attempt["current"]:
                    label += " (earlier target)"
                content += "<details><summary>" + escape(label) + "</summary><p>" + escape(attempt["limitations"]) + "</p>"
                content += "<pre>" + escape(json.dumps(attempt, indent=2, ensure_ascii=False)) + "</pre></details>"
        meta = c["curation"]
        status = {"files-listed":"weight files listed", "restricted":"restricted access",
                  "path-only":"path listed without weight files", "redirect":"link redirects"}.get(meta.get("artifact"))
        if "Weights" in c["links"] and status:
            content += "<p>Weights check · "+escape(status+" on "+meta["artifact_date"])+"</p>"
        if meta.get("compute_source"):
            content += "<p>Compute · "+escape(meta["compute_source"])+"</p>"
        content += "<h2>Sources and artifacts</h2><ul>" + "".join(
            f"<li>{link(url, label)}</li>" for label, url in c["links"].items()) + "</ul>"
        page(f"/organisms/{c['id']}/", c["name"], c["behavior"], content)
    snapshot = out / "api/v1/catalog.json"
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_text(json.dumps({"families": groups, "cards": [
        {**c, "family": membership.get(c["id"])} for c in cards]}, separators=(",", ":")))
    (out / "sitemap.xml").write_text('<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
        "".join(f"<url><loc>{SITE}{p}</loc></url>" for p in ["/", "/catalog.html", "/about.html", "/agents/", *paths]) + "</urlset>")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
