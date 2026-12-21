"""Validate source cards and build the static site using the standard library."""
from agent_pages import publish
from reproduction import annotate, REGISTRY
from curation import derive, validate_curation, QUESTIONS, observations

import datetime
import html
import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"id", "version", "name", "type", "tags", "behavior", "setup", "evidence", "limitation", "links"}
SIZE_FIELDS = {"params", "base_model", "license"}
BASE_FIELDS = SIZE_FIELDS | {"base_model_url"}
LINKS = {"Paper", "Code", "Weights", "Evaluation", "Dataset", "Project", "Independent replication"}


HF_ID = re.compile(r"[\w][\w.-]*/[\w.-]+")


def check_base(card):
    """base_model is a Hugging Face ID, and base_model_url links it."""
    base, url = card.get("base_model"), card.get("base_model_url")
    if base is not None and not (isinstance(base, str) and HF_ID.fullmatch(base)):
        raise ValueError("base_model must be a Hugging Face repository ID or null")
    if url != ("https://huggingface.co/" + base if base else None):
        raise ValueError("base_model_url must be the Hugging Face page of base_model, or null when base_model is null")


def validate(card):
    # v1.0 cards have no added date. v1.1 cards require one. v1.2 cards also require params, base_model and license.
    # v1.3 cards also require base_model_url. v2.0 cards add curation and may include the four base fields.
    version = card.get("version")
    fields = {"1.0": FIELDS, "1.1": FIELDS | {"added"}, "1.2": FIELDS | {"added"} | SIZE_FIELDS,
              "1.3": FIELDS | {"added"} | BASE_FIELDS, "2.0": FIELDS | {"added", "curation"}}.get(version)
    optional = (BASE_FIELDS if version == "2.0" else set()) | {"published"}
    if fields is None or not fields <= set(card) <= fields | optional:
        raise ValueError("Expected the exact v1.0, v1.1, v1.2, v1.3 or v2.0 fields")
    if "params" in card:
        if not (card["params"] is None or (type(card["params"]) is int and card["params"] > 0)):
            raise ValueError("params must be a positive integer or null")
    if "license" in card and not (card["license"] is None or (isinstance(card["license"], str) and 0 < len(card["license"]) <= 200)):
        raise ValueError("license must be a short string or null")
    if "base_model_url" in card:
        check_base({"base_model": card.get("base_model"), "base_model_url": card.get("base_model_url")})
    if "added" in card:
        try:
            datetime.date.fromisoformat(card["added"])
        except (TypeError, ValueError):
            raise ValueError("Added date must be YYYY-MM-DD") from None
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", card["added"]):
            raise ValueError("Added date must be YYYY-MM-DD")
    if "published" in card and not (isinstance(card["published"], str) and re.fullmatch(r"\d{4}-(?:0[1-9]|1[0-2])", card["published"])):
        raise ValueError("published must be YYYY-MM")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", card["id"]) or len(card["id"]) > 100:
        raise ValueError("Invalid organism id")
    if card["type"] not in ("LLM", "Swarm"):
        raise ValueError("Unknown organism type")
    prose = [card[k] for k in ("name", "behavior", "setup", "evidence", "limitation")]
    if not all(isinstance(s, str) and s.strip() for s in prose) or sum(len(s.split()) for s in prose) > 200:
        raise ValueError("Card needs all four sections within 200 words")
    if not isinstance(card["tags"], list) or not 1 <= len(card["tags"]) <= 6 or not all(isinstance(t, str) and 0 < len(t) <= 50 for t in card["tags"]):
        raise ValueError("Expected one to six topic tags")
    links = card["links"]
    if "Paper" not in links or set(links) - LINKS:
        raise ValueError("Invalid resource labels or missing paper")
    for url in links.values():
        p = urlsplit(url)
        if p.scheme != "https" or not p.hostname or p.username or p.password or any(c.isspace() for c in url):
            raise ValueError("Expected public HTTPS links")

    if "curation" in card:
        validate_curation(card)


def catalog():
    cards = []
    for path in sorted((ROOT / "cards").glob("*.json")):
        card = json.loads(path.read_text())
        validate(card)
        if path.stem != card["id"]:
            raise ValueError(f"Card ID must match {path}")
        cards.append(card)
    return cards


def inline(text):
    """Render the inline markdown the docs use: code, bold, italic and links."""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{html.escape(m[2])}">{m[1]}</a>', text)


def markdown(source):
    """Convert the small markdown subset of docs/guide.md to HTML: headings, paragraphs,
    lists, tables and fenced code. Standard library only."""
    out, lines, i = [], source.split("\n"), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            code = []
            i += 1
            while not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
        elif m := re.match(r"(#{1,3}) (.+)", line):
            level = len(m[1])
            slug = re.sub(r"[^a-z0-9]+", "-", m[2].lower()).strip("-")
            out.append(f'<h{level} id="{slug}">{inline(m[2])}</h{level}>')
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            i -= 1
            head = "".join(f"<th scope=\"col\">{inline(c)}</th>" for c in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in rows[2:])
            out.append(f'<div class="table-wrap"><table class="grid"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
        elif re.match(r"(?:- |\d+\. )", line):
            tag = "ol" if line[0].isdigit() else "ul"
            items = []
            while i < len(lines) and re.match(r"(?:- |\d+\. )", lines[i]):
                items.append(re.sub(r"^(?:- |\d+\. )", "", lines[i]))
                i += 1
            i -= 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(item)}</li>" for item in items) + f"</{tag}>")
        elif line.strip():
            para = [line]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"(?:```|#|\||- |\d+\. )", lines[i + 1]):
                i += 1
                para.append(lines[i])
            out.append("<p>" + inline(" ".join(para)) + "</p>")
        i += 1
    return "\n".join(out)


def added_commits():
    """Map each card ID to the short hash of the commit that added its file.

    Needs the full git history. In a shallow clone, or outside a repository, the
    map is empty and the site omits the commit reference.
    """
    git = lambda *args: subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    if git("rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        print("Warning: no full git history, so cards carry no commit reference")
        return {}
    log = git("log", "--diff-filter=A", "--name-only", "--format=%x00%h", "--", "cards").stdout
    commits = {}
    # Newest first, so the last hash seen for a file is the oldest commit that added it.
    for block in log.split("\0")[1:]:
        short, *files = block.split("\n")
        for name in filter(None, files):
            commits[Path(name).stem] = short
    return commits


def check_topics(cards):
    """Check topics.json, which maps fine-grained card tags to the higher-level topics the site shows.

    Cards keep their fine-grained tags. An unmapped tag is a warning, not an error, so a
    discovery proposal with a new tag still builds. The site lists such cards under "Other".
    """
    topics = json.loads((ROOT / "topics.json").read_text())
    names = [group["name"] for group in topics["groups"]]
    if len(set(names)) != len(names) or "Other" in names:
        raise ValueError("topics.json needs unique group names, and none named Other")
    mapped = {tag for group in topics["groups"] for tag in group["tags"]} | set(topics["unlisted"])
    used = {tag for card in cards for tag in card["tags"]}
    for group in topics["groups"]:
        if not group.get("emoji", "").strip() or len(group["emoji"]) > 8:
            raise ValueError(f"topics.json group {group['name']} needs an emoji")
        if not group["tags"] or not group["summary"].strip():
            raise ValueError(f"topics.json group {group['name']} needs a summary and tags")
    if mapped - used:
        raise ValueError(f"topics.json names tags no card uses: {sorted(mapped - used)}")
    if used - mapped:
        print(f"Warning: add these tags to topics.json: {sorted(used - mapped)}")


def check_tooling(cards):
    """Return a map from card ID to the libraries named by its Code repository, from tooling.json."""
    tooling = json.loads((ROOT / "tooling.json").read_text())
    repo_of = lambda card: (m := re.match(r"https://github\.com/([^/]+/[^/#?]+)", card["links"].get("Code", ""))) and m[1]
    known = {repo_of(card) for card in cards}
    unknown = set(tooling["repos"]) - known
    if unknown:
        raise ValueError(f"tooling.json names repositories no card links: {sorted(unknown)}")
    bad = {lib for libs in tooling["repos"].values() for lib in libs} - set(tooling["libraries"])
    if bad:
        raise ValueError(f"tooling.json uses unlisted libraries: {sorted(bad)}")
    return tooling["libraries"], {card["id"]: tooling["repos"].get(repo_of(card), []) for card in cards}


def check_inference(cards):
    """Read inference.json, the snapshot made by scripts/inference.py. Return a function from a repository ID to its providers."""
    path = ROOT / "inference.json"
    snapshot = json.loads(path.read_text()) if path.exists() else {"providers": {}}
    return lambda repo: snapshot["providers"].get(repo) or []


def served(item, providers):
    """Providers that serve the weights repository of an item, and providers that serve its base model."""
    match = re.match(r"https://huggingface\.co/(?!collections/|datasets/|spaces/)([^/]+/[^/#?]+)", item["links"].get("Weights", ""))
    return (providers(match[1]) if match else []), (providers(item["base_model"]) if item.get("base_model") else [])


def pack(cards, commits, tooling, providers=lambda repo: []):
    """Store the catalog by column, with repeated prose and tags held once.

    Variants in a family share most of their text, so this halves the file the
    browser has to parse. app.js rebuilds the card objects in unpack().
    """
    strings = {}

    def index(text):
        return strings.setdefault(text, len(strings))

    libraries, by_card = tooling
    labels = sorted(LINKS)
    pairs = [served(card, providers) for card in cards]
    names = sorted({name for pair in pairs for part in pair for name in part})
    packed = {
        "id": [card["id"] for card in cards],
        "name": [card["name"] for card in cards],
        "questions": {k:q for k,(q,_) in QUESTIONS.items()},
        "curation": [index(json.dumps(c.get("curation") or derive(c),sort_keys=True)) for c in cards],
        "swarm": [i for i, card in enumerate(cards) if card["type"] == "Swarm"],
        "added": [card.get("added", "") for card in cards],
        "published": [card.get("published", "") for card in cards],
        "params": [card.get("params") or 0 for card in cards],
        "base": [index(card["base_model"]) if card.get("base_model") else -1 for card in cards],
        "baseurl": [index(card["base_model_url"]) if card.get("base_model_url") else -1 for card in cards],
        "license": [index(card["license"]) if card.get("license") else -1 for card in cards],
        "commit": [commits.get(card["id"], "") for card in cards],
        "tools": libraries,
        "tooling": [[libraries.index(lib) for lib in by_card[card["id"]]] for card in cards],
        "providers": names,
        "serve": [[names.index(n) for n in pair[0]] for pair in pairs],
        "servebase": [[names.index(n) for n in pair[1]] for pair in pairs],
        "tags": [[index(tag) for tag in card["tags"]] for card in cards],
        "text": [[index(card[field]) for field in ("behavior", "setup", "evidence", "limitation")] for card in cards],
        "links": [[part for label, url in card["links"].items() for part in (labels.index(label), url)] for card in cards],
    }
    return {"labels": labels, "strings": list(strings), **packed}


if __name__ == "__main__":
    cards = catalog()
    out = ROOT / "_site"
    out.mkdir(exist_ok=True)
    check_topics(cards)
    popularity = json.loads((ROOT / "popularity.json").read_text())
    unknown = set(popularity["organisms"]) - {card["id"] for card in cards}
    if unknown:
        raise ValueError(f"popularity.json names unknown organisms: {sorted(unknown)}")
    families = json.loads((ROOT / "families.json").read_text())
    members = {}
    for family in families:
        group = []
        for card in cards:
            matches = (card["id"].startswith(family["prefix"]) if "prefix" in family
                       else card["links"]["Paper"] == family["paper"])
            if matches:
                if card["id"] in members:
                    raise ValueError(f"Overlapping families for {card['id']}")
                members[card["id"]] = family["name"]
                group.append(card["id"])
        if not group:
            raise ValueError(f"No cards in {family['name']}")
        family["members"] = group
    inventory = json.loads((ROOT/"research/inventory.json").read_text())
    for c in cards:
        c["curation"] = dict(c.get("curation") or derive(c))
        observations(c,inventory)
    annotate(cards, json.loads(REGISTRY.read_text()))
    publish(out, cards, families)
    shutil.copytree(ROOT / "agents", out / "agents", dirs_exist_ok=True)
    shutil.copy(ROOT / "llms.txt", out / "llms.txt")
    (out / "family-index.json").write_text(json.dumps(families, ensure_ascii=False))
    for name in ("index.html", "catalog.html", "card.html", "about.html", "style.css", "app.js", "params-slider.js", "popularity.json", "topics.json"):
        shutil.copy(ROOT / name, out / name)
    page = (ROOT / "docs.html").read_text().replace("<!--DOCS-->", markdown((ROOT / "docs/guide.md").read_text()))
    (out / "docs.html").write_text(page)
    shutil.copytree(ROOT / "assets", out / "assets", dirs_exist_ok=True)
    (out / "catalog.json").write_text(json.dumps(pack(cards, added_commits(), check_tooling(cards), check_inference(cards)), ensure_ascii=False, separators=(",", ":")))
    shutil.copy(ROOT / "catalog.html", out / "catalog.html")
    missing = sum(1 for c in cards if not c.get("base_model_url"))
    print(f"Built {len(cards)} validated cards")
    print(f"{len(cards) - missing} cards link a base model. {missing} do not.")
