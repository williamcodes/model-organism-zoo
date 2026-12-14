import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from catalog import ROOT, catalog


class Topics(unittest.TestCase):
    def test_topics_have_emojis(self):
        for group in json.loads((ROOT / "topics.json").read_text())["groups"]:
            self.assertTrue(group["emoji"].strip(), group["name"])


class Cards(unittest.TestCase):
    def test_base_model_links_to_hugging_face(self):
        cards = catalog()
        for card in cards:
            self.assertIn("base_model_url", card, card["id"])
            self.assertEqual(card["base_model_url"], "https://huggingface.co/" + card["base_model"] if card["base_model"] else None)
        self.assertGreater(sum(1 for c in cards if c["base_model_url"]), 2000)


class Published(unittest.TestCase):
    def test_published_is_a_year_month(self):
        from catalog import validate
        cards = catalog()
        self.assertGreater(sum(1 for c in cards if c.get("published")), 2400)
        card = dict(cards[0])
        for bad in ("2026-13", "2026-6", "2026-06-01", 202606):
            with self.assertRaises(ValueError, msg=str(bad)):
                validate({**card, "published": bad})
        validate({**card, "published": "2026-06"})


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


if __name__ == "__main__":
    unittest.main()
