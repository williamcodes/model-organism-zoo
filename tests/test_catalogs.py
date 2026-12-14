import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from catalog import ROOT, catalog
from entries import SPEC, entries, validate_entry
import scrape_catalog


class Entries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = entries()

    def mutate(self, catalog_name, change):
        entry = copy.deepcopy(self.groups[catalog_name][0])
        change(entry)
        return entry

    def test_every_catalog_has_a_seed_and_validates(self):
        for name in SPEC["catalogs"]:
            self.assertTrue(self.groups[name], name)

    def test_rejects_bad_entries(self):
        cases = {
            "unknown kind": ("evals", lambda e: e.update(kind="nope")),
            "missing required detail": ("evals", lambda e: e["details"].pop("item_format")),
            "unknown detail": ("evals", lambda e: e["details"].update(extra=1)),
            "bad enum": ("evals", lambda e: e["details"].update(scoring="vibes")),
            "no primary link": ("evals", lambda e: e.update(links={"Evaluation": "https://example.com/x"})),
            "label from another catalog": ("evals", lambda e: e["links"].update(Source="https://example.com/x")),
            "http link": ("evals", lambda e: e["links"].update(Paper="http://example.com/x")),
            "base url does not match": ("interp", lambda e: e.update(base_model_url="https://huggingface.co/other/model")),
            "interp without base model": ("interp", lambda e: e.update(base_model=None, base_model_url=None)),
            "unknown modality": ("evals", lambda e: e["details"].update(modalities=["smell"])),
            "unknown data format": ("incidents", lambda e: e["details"].update(data_format=["pdf"])),
            "rows not an integer": ("evals", lambda e: e["details"].update(rows=1.5)),
            "missing modalities": ("evals", lambda e: e["details"].pop("modalities")),
            "period reversed": ("incidents", lambda e: e["details"].update(period_start="2026-05", period_end="2025-01")),
            "too many words": ("evals", lambda e: e.update(behavior="word " * 201)),
        }
        for label, (name, change) in cases.items():
            with self.assertRaises(ValueError, msg=label):
                validate_entry(self.mutate(name, change), name)

    def test_base_url_must_be_null_without_base_model(self):
        entry = self.mutate("evals", lambda e: e.update(base_model=None, base_model_url="https://platform.openai.com/docs/models/gpt-4o"))
        with self.assertRaises(ValueError):
            validate_entry(entry, "evals")


class Spec(unittest.TestCase):
    def test_every_kind_has_an_emoji_and_every_filter_exists(self):
        sizes = SPEC["size_buckets"]
        self.assertEqual(len(sizes), 8)
        known = {"kind", "type", "modalities", "data_format", "rows", "inference", "params"}
        for name, spec in SPEC["catalogs"].items():
            self.assertEqual(set(spec["kinds"]), set(spec["kind_emoji"]), name)
            self.assertTrue(spec["emoji"], name)
            self.assertLessEqual(set(spec["filters"]), known, name)
            for field in spec["filters"]:
                if field in ("modalities", "data_format", "rows"):
                    self.assertIn(field, spec["fields"], name)

    def test_topics_have_emojis(self):
        for group in json.loads((ROOT / "topics.json").read_text())["groups"]:
            self.assertTrue(group["emoji"].strip(), group["name"])


class Docs(unittest.TestCase):
    def test_catalogs_doc_is_current(self):
        from catalog_docs import build
        self.assertEqual((ROOT / "docs/catalogs.md").read_text(), build(), "Run python3 scripts/catalog_docs.py")


class Cards(unittest.TestCase):
    def test_base_model_links_to_hugging_face(self):
        cards = catalog()
        for card in cards:
            self.assertIn("base_model_url", card, card["id"])
            self.assertEqual(card["base_model_url"], "https://huggingface.co/" + card["base_model"] if card["base_model"] else None)
        self.assertGreater(sum(1 for c in cards if c["base_model_url"]), 2000)


class Inference(unittest.TestCase):
    def test_served_reads_weights_and_base(self):
        from catalog import served, pack
        item = {"links": {"Weights": "https://huggingface.co/org/model/tree/main/x"}, "base_model": "meta/base"}
        lookup = {"org/model": ["a"], "meta/base": ["b", "c"]}.get
        self.assertEqual(served(item, lambda r: lookup(r, [])), (["a"], ["b", "c"]))
        self.assertEqual(served({"links": {"Weights": "https://huggingface.co/collections/x/y"}, "base_model": None}, lambda r: ["z"]), ([], []))

    def test_pack_carries_providers(self):
        from catalog import pack
        card = dict(self.card(), links={"Paper": "https://arxiv.org/abs/1", "Weights": "https://huggingface.co/o/m"})
        packed = pack([card], {}, ([], {card["id"]: []}), lambda r: ["p1"] if r == "o/m" else [])
        self.assertEqual(packed["providers"], ["p1"])
        self.assertEqual((packed["serve"], packed["servebase"]), ([[0]], [[]]))

    def card(self):
        return next(c for c in catalog() if c["base_model"])


class Scraper(unittest.TestCase):
    ITEM = {"id": "org/sae-gpt2", "cardData": {"license": "mit", "base_model": "openai-community/gpt2"},
            "createdAt": "2025-01-02T03:04:05Z", "tags": ["arxiv:2408.05147", "saelens"], "downloads": 7,
            "safetensors": {"total": 123}}

    def source(self, scope="models"):
        return {"id": "t", "kind": "hf-hub", "scope": scope, "search": ["sae"],
                "map": {"id": "links.Weights", "cardData.base_model": "base_model", "cardData.license": "license",
                        "safetensors.total": "params", "createdAt": "lead.released", "tags[arxiv:*]": "links.Paper"}}

    def test_hf_lead_maps_fields(self):
        lead = scrape_catalog.hf_lead(self.source(), "models", self.ITEM)
        self.assertEqual(lead["links"], {"Weights": "https://huggingface.co/org/sae-gpt2", "Paper": "https://arxiv.org/abs/2408.05147"})
        self.assertEqual((lead["license"], lead["params"], lead["base_model_url"]), ("mit", 123, "https://huggingface.co/openai-community/gpt2"))
        self.assertEqual(lead["lead"]["released"], "2025-01-02")

    def test_dataset_urls_use_the_datasets_path(self):
        lead = scrape_catalog.hf_lead(self.source("datasets"), "datasets", self.ITEM)
        self.assertEqual(lead["links"]["Weights"], "https://huggingface.co/datasets/org/sae-gpt2")

    def test_collect_drops_known_urls_and_duplicates(self):
        calls = []
        def fetch(url):
            calls.append(url)
            return [self.ITEM, self.ITEM, dict(self.ITEM, id="org/other")]
        result = scrape_catalog.collect("interp", fetch=fetch, limit=3, known={"https://huggingface.co/org/other"})
        self.assertEqual([l["id"] for l in result["leads"]], ["org/sae-gpt2"])
        self.assertTrue(all("expand%5B%5D=safetensors" in c for c in calls if "/models?" in c))
        self.assertEqual([s["source"] for s in result["skipped_sources"]], ["arxiv-interp"])

    def test_mediawiki_lead(self):
        source = {"id": "w", "kind": "mediawiki", "api": "https://de.wikipedia.org/w/api.php", "search": ["x"]}
        hit = {"title": "KI Agent", "pageid": 5, "snippet": "a <span>b</span>", "wordcount": 9}
        lead = scrape_catalog.mediawiki_leads(source, fetch=lambda url: {"query": {"search": [hit]}})[0]
        self.assertEqual(lead["links"]["Source"], "https://de.wikipedia.org/wiki/KI_Agent")
        self.assertEqual(lead["lead"]["snippet"], "a b")


if __name__ == "__main__":
    unittest.main()
