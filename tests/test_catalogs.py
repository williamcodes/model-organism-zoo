import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from catalog import ROOT, catalog
from entries import SPEC, entries, validate_entry
import scrape_catalog
import catalog_collect
import catalog_check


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
    FEED = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2501.00001v2</id>
      <title>Sparse  autoencoders for X</title><published>2025-01-03T00:00:00Z</published>
      <summary>We release SAEs at https://huggingface.co/org/saes.</summary></entry></feed>"""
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
            if "export.arxiv.org" in url:
                return self.FEED
            return [self.ITEM, self.ITEM, dict(self.ITEM, id="org/other")]
        result = scrape_catalog.collect("interp", fetch=fetch, limit=3, known={"https://huggingface.co/org/other"})
        self.assertEqual([l["id"] for l in result["leads"]], ["org/sae-gpt2", "2501.00001"])
        self.assertTrue(all("expand%5B%5D=safetensors" in c for c in calls if "/models?" in c))
        self.assertEqual(result["skipped_sources"], [])

    def test_mediawiki_lead(self):
        source = {"id": "w", "kind": "mediawiki", "api": "https://de.wikipedia.org/w/api.php", "search": ["x"]}
        hit = {"title": "KI Agent", "pageid": 5, "snippet": "a <span>b</span>", "wordcount": 9}
        lead = scrape_catalog.mediawiki_leads(source, fetch=lambda url: {"query": {"search": [hit]}})[0]
        self.assertEqual(lead["links"]["Source"], "https://de.wikipedia.org/wiki/KI_Agent")
        self.assertEqual(lead["lead"]["snippet"], "a b")


class Discovery(unittest.TestCase):
    """The catalog discovery job: collector, screening, ranking, cooldown, critic and budget."""

    def test_arxiv_lead_and_window(self):
        urls = []
        source = {"id": "a", "kind": "arxiv", "query": ["sparse autoencoder"]}
        leads = scrape_catalog.arxiv_leads(source, fetch=lambda u: urls.append(u) or Scraper.FEED, since="20250101", until="20250102")
        self.assertEqual(leads[0]["links"], {"Paper": "https://arxiv.org/abs/2501.00001"})
        self.assertEqual((leads[0]["name"], leads[0]["lead"]["released"]), ("Sparse autoencoders for X", "2025-01-03"))
        self.assertEqual(leads[0]["lead"]["artifacts"], ["https://huggingface.co/org/saes"])
        self.assertIn("all%3Asparse+AND+all%3Aautoencoder+AND+submittedDate", urls[0])

    def test_screen(self):
        arxiv, hub = {"kind": "arxiv"}, {"kind": "hf-hub"}
        lead = lambda name, links=None, **meta: {"name": name, "links": links or {}, "lead": meta}
        self.assertEqual(catalog_collect.screen("evals", arxiv, lead("Cooking with LLMs")), "no topic signal")
        self.assertIsNone(catalog_collect.screen("evals", arxiv, lead("A sycophancy benchmark")))
        self.assertEqual(catalog_collect.screen("interp", arxiv, lead("Probing theory", snippet="We prove a bound.")), "no-artifact")
        self.assertEqual(catalog_collect.screen("guardrails", hub, lead("org/LlamaGuard-GGUF")), "quantization")
        self.assertEqual(catalog_collect.screen("interp", hub, lead("me/sae", {"Weights": "w"}, downloads=5)), "small-release")
        self.assertIsNone(catalog_collect.screen("interp", hub, lead("me/sae", {"Weights": "w", "Paper": "p"}, downloads=5)))
        self.assertEqual(catalog_collect.screen("interp", hub, lead("Saegus/reranker", {"Weights": "w", "Paper": "p"})), "no topic signal")
        self.assertIsNone(catalog_collect.screen("interp", hub, lead("me/emotion-probes", {"Weights": "w", "Paper": "p"})))

    def test_rank_and_cooldown(self):
        rows = {
            "a": {"name": "a", "links": {"Weights": "w"}, "downloads": 900, "reason": "candidate", "review": "agent"},
            "b": {"name": "b", "links": {"Paper": "p", "Weights": "w"}, "downloads": 3, "reason": "candidate", "review": "agent"},
            "c": {"name": "c", "links": {"Paper": "p", "Weights": "w"}, "downloads": 50, "reason": "candidate", "review": "agent",
                  "screened_out": "2026-12-01"},
            "d": {"name": "d", "links": {"Source": "s"}, "reason": "human-review", "review": "human", "sources": ["x"]},
            "e": {"name": "e", "links": {"Weights": "w"}, "reason": "published", "review": "agent"},
        }
        agent, human = catalog_collect.choose(rows, "2026-12-14")
        self.assertEqual([r["key"] for r in agent], ["b", "a"])
        self.assertEqual([r["key"] for r in human], ["d"])
        agent, _ = catalog_collect.choose(rows, "2027-01-20")
        self.assertEqual([r["key"] for r in agent], ["c", "b", "a"])

    def test_releases_that_share_a_paper_stay_apart(self):
        a = {"name": "a/x", "links": {"Weights": "https://huggingface.co/a/x", "Paper": "https://arxiv.org/abs/2209.11055"}}
        b = {"name": "b/y", "links": {"Weights": "https://huggingface.co/b/y", "Paper": "https://arxiv.org/abs/2209.11055"}}
        self.assertNotEqual(catalog_collect.key_of(a), catalog_collect.key_of(b))

    def test_run_records_coverage_and_known(self):
        ledger = {}
        def fetch(url):
            if "export.arxiv.org" in url:
                return Scraper.FEED
            return [Scraper.ITEM]
        catalog_collect.run("interp", ledger, "2026-12-14", "daily", {"https://huggingface.co/org/sae-gpt2"}, fetch=fetch, limit=2)
        run = ledger["runs"][-1]
        self.assertEqual([c["status"] for c in run["coverage"]], ["bounded sample", "bounded sample"])
        self.assertEqual(ledger["candidates"]["https://huggingface.co/org/sae-gpt2"]["reason"], "published")
        self.assertEqual([r["key"] for r in run["shortlist"]], ["https://arxiv.org/abs/2501.00001"])

    def test_critic(self):
        groups = entries()
        known = [(c, e) for c, group in groups.items() for e in group]
        entry = copy.deepcopy(groups["interp"][0])
        consulted = {catalog_check.primary(entry)}
        self.assertTrue(any("possible duplicate" in i for i in catalog_check.critique([("interp", entry)], known, [], consulted)))
        entry.update(id="new-sae", name="New SAE", links={"Paper": "https://arxiv.org/abs/2501.00009"})
        self.assertEqual(catalog_check.critique([("interp", entry)], known, [], {"https://arxiv.org/abs/2501.00009"}), [])
        self.assertTrue(any("missing primary" in i for i in catalog_check.critique([("interp", entry)], known, [], set())))
        twice = catalog_check.critique([("interp", entry), ("interp", dict(entry, id="other", name="Other", links={"Paper": "https://arxiv.org/abs/2501.00010"}))],
                                       known, [], {"https://arxiv.org/abs/2501.00009", "https://arxiv.org/abs/2501.00010"})
        self.assertTrue(any("second draft" in i for i in twice))

    def test_evidence(self):
        entry = copy.deepcopy(entries()["interp"][0])
        entry["links"] = {"Paper": "https://arxiv.org/abs/2501.00009"}
        entry["evidence"] = "Reported 91% variance explained on held out text."
        page = "<p>" + entry["behavior"] + " We find 91% variance explained on held out text.</p>"
        cite = {"locator": "Table 1", "excerpt": "We find 91% variance explained on held out text."}
        self.assertEqual(catalog_check.inspect(entry, cite, read=lambda url: page), [])
        self.assertIn("percentage missing from primary page", catalog_check.inspect(entry, cite, read=lambda url: page.replace("91%", "90%")))

    def test_extract_report(self):
        from catalog_discover import extract
        self.assertEqual(extract('Here is the report:\n```json\n{"entries": {}, "sources": ["u"]}\n```'), {"entries": {}, "sources": ["u"]})
        self.assertEqual(extract('{"a": 1} then {"error": "no search"}'), {"error": "no search"})
        with self.assertRaises(ValueError):
            extract("I could not finish.")

    def test_openrouter_cap_and_request(self):
        import io, os
        import openrouter
        sent = []
        class Reply(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): return False
        def open_url(request, timeout):
            if request.full_url.endswith("/models"):
                return Reply(json.dumps({"data": [{"id": "m", "pricing": {"prompt": "0.0000001", "completion": "0.0000005"}}]}).encode())
            sent.append(json.loads(request.data))
            return Reply(json.dumps({"model": "m", "usage": {"cost": 0.002}, "choices": [{"message": {"content": "{}"}}]}).encode())
        os.environ["OPENROUTER_API_KEY"] = "test"
        try:
            with self.assertRaises(RuntimeError):
                openrouter.call("x" * 3000, {}, budget=0.001, model="m", max_tokens=8000, open_url=open_url)
            self.assertEqual(sent, [])
            result, worst = openrouter.call("x" * 3000, {}, budget=0.01, model="m", max_tokens=8000, open_url=open_url)
            self.assertAlmostEqual(worst, 1000 * 1e-7 + 8000 * 5e-7)
            self.assertEqual((sent[0]["model"], sent[0]["max_tokens"], sent[0]["response_format"]["type"]), ("m", 8000, "json_schema"))
            self.assertEqual(result["usage"]["cost"], 0.002)
        finally:
            del os.environ["OPENROUTER_API_KEY"]

    def test_openrouter_pages(self):
        import openrouter
        rows = {"evals": [{"links": {"Dataset": "https://huggingface.co/datasets/a/b", "Paper": "https://arxiv.org/abs/2501.00001v2", "Code": "https://x"}}]}
        def read(url):
            if "arxiv" in url:
                return "<p>Paper text</p>"
            raise ValueError("outside metadata hosts")
        pages, failed = openrouter.pages_for(rows, read=read)
        self.assertEqual(pages, {"https://arxiv.org/abs/2501.00001": "paper text"})
        self.assertEqual(list(failed), ["https://huggingface.co/datasets/a/b"])

    def test_shared_budget_reserve(self):
        from guard import reserve
        runs = [dict(id=i, run_attempt=1) for i in range(17)]
        self.assertEqual(reserve(runs, 3, 155), 85)
        with self.assertRaises(ValueError):
            reserve(runs, 3, 155, keep=75)
        self.assertEqual(reserve(runs[:16], 3, 155, keep=75), 80)


if __name__ == "__main__":
    unittest.main()
