"""Reconcile the Zoo's public Hugging Face collection with reviewed family cards."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from huggingface_hub import HfApi

ORG = "model-organism-zoo"
TITLE = "Model organisms of AI misalignment"
ROOT = Path(__file__).resolve().parents[1]


def resource(url):
    parts = urlsplit(url)
    path = parts.path.strip("/").split("/")
    if parts.scheme != "https" or parts.netloc != "huggingface.co":
        return None
    if len(path) == 3 and path[0] == "collections":
        return "collection", "/".join(path[1:])
    if len(path) >= 2 and path[0] not in {"datasets", "spaces", "collections", "papers"}:
        if len(path) == 2 or path[2] in {"tree", "blob", "resolve"}:
            return "model", "/".join(path[:2])
    return None


def representatives(snapshot, api):
    choices = {}
    skipped = []
    for slug, family in snapshot["families"].items():
        candidates = [c for c in snapshot["cards"] if c["family"] == slug]
        candidates.sort(key=lambda c: ("control" in c["name"].lower(), c["id"]))
        for card in candidates:
            item = resource(card["links"].get("Weights", ""))
            if not item:
                continue
            kind, repo = item
            if kind == "collection":
                models = sorted(i.item_id for i in api.get_collection(repo).items if i.item_type == "model")
                if not models:
                    continue
                repo = models[0]
            if repo in choices:
                continue
            info = api.model_info(repo, token=False)
            if info.private:
                continue
            choices[info.id] = f"{family['summary']} All family cards: {family['url']}"
            break
        else:
            skipped.append(family["name"])
    return choices, skipped


def sync(api, choices):
    collection = api.create_collection(TITLE, namespace=ORG, private=False, exists_ok=True,
                                       description="One representative model repository per family with public Hugging Face weights. Browse all checkpoints at https://modelorganismzoo.com/families/")
    if collection.owner != ORG or collection.private:
        raise ValueError("Expected the Zoo's public collection")
    current = {i.item_id: i for i in collection.items if i.item_type == "model"}
    for repo, note in choices.items():
        if repo not in current:
            api.add_collection_item(collection.slug, item_id=repo, item_type="model", note=note)
        elif current[repo].note != note:
            api.update_collection_item(collection.slug, current[repo].item_object_id, note=note)
    for repo, item in current.items():
        if repo not in choices and "All family cards: https://modelorganismzoo.com/families/" in (item.note or ""):
            api.delete_collection_item(collection.slug, item.item_object_id)
    public = HfApi(token=False).get_collection(collection.slug)
    received = {i.item_id: i.note for i in public.items if i.item_type == "model"}
    if any(received.get(repo) != note for repo, note in choices.items()):
        raise RuntimeError("Public collection verification failed")
    print(public.url)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    snapshot = json.loads((ROOT / "_site/api/v1/catalog.json").read_text())
    choices, skipped = representatives(snapshot, HfApi(token=False))
    if not choices:
        raise RuntimeError("No public model repositories found")
    for repo, note in choices.items():
        print(repo, note)
    print(f"{len(choices)} representative repositories. Families without a representative:", ", ".join(skipped))
    if args.publish:
        sync(HfApi(token=os.environ["HF_COLLECTION_TOKEN"]), choices)
