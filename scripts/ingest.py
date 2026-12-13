"""Expand a reviewed manifest into a separate draft directory, never into cards/."""
import argparse
import json
from pathlib import Path
from catalog import ROOT, catalog
from guard import critique
from curation import derive


def expand(manifest):
    base = manifest["template"]
    for row in manifest["variants"]:
        c = {**base, **row}
        c["links"] = {**base["links"], **row.get("links",{})}
        c["curation"] = derive(c)
        yield c


def stage(manifest, output, known):
    if (ROOT/"cards").resolve() in [output.resolve(), *output.resolve().parents]:
        raise ValueError("Use a separate draft directory")
    rows = list(expand(manifest))
    issues = critique(rows,known,set(manifest["consulted"]))
    if not rows or issues:
        raise ValueError(issues)
    family = manifest.get("family")
    if family and not all(c["id"].startswith(family["prefix"]) for c in rows):
        raise ValueError("Family mismatch")
    output.mkdir(parents=True,exist_ok=False)
    for card in rows:
        (output/(card["id"]+".json")).write_text(json.dumps(card,indent=2,ensure_ascii=False)+"\n")
    print(len(rows),"drafts. Check claim locators, family and pending work before proposing.")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--pending",type=Path)
    args = parser.parse_args()
    pending = json.loads(args.pending.read_text()) if args.pending else []
    stage(json.loads(args.manifest.read_text()),args.output,catalog()+pending)
