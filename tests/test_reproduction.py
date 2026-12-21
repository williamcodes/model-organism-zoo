"""Synthetic records only. No requests or model execution."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agent_pages
from catalog import pack
from curation import derive, observations
from reproduction import annotate, assess, fingerprint, screen


def fixture():
    links = {k: "https://example.invalid/" + k for k in
             ("Paper", "Weights", "Code", "Evaluation", "Independent replication")}
    card = dict(id="toy", name="Toy", type="LLM", tags=[], links=links,
                behavior="Responds blue to a square", setup="Show two squares",
                evidence="Reported 100%", limitation="Two examples")
    card["curation"] = derive(card)
    observations(card, {"date":"2026-01-01","urls":{links["Weights"]:"weight files listed"}})
    return card


def attempt(card):
    # Simulate reviewer attestations for the positive path in memory only.
    return dict(id="test-only", card=card["id"], target=fingerprint(card), date="2026-01-02",
                kind="behavioral", operator="runner", limitations="Synthetic <example>",
                configuration=dict(model="toy", revision="v1", evaluation="squares",
                                   evaluation_revision="v2", protocol="Two fixed prompts",
                                   environment="test", decoding="greedy", metric="blue response",
                                   planned_trials=2, minimum_hits=2),
                evidence=dict(log="https://example.invalid/run", sha256="a"*64,
                              trials=[dict(case=str(i), observation="blue", hit=True) for i in range(2)]),
                review=dict(reviewer="reviewer", independent=True, matches_target=True,
                            verified_log=True, real_execution=True, criterion_predeclared=True,
                            decision="https://github.com/williamcodes/model-organism-zoo/pull/123"))


class Reproduction(unittest.TestCase):
    def test_metadata_is_not_behavior(self):
        c = fixture()
        annotate([c], [])
        self.assertEqual(c["curation"]["replication"], "linked")
        self.assertEqual(c["curation"]["prescreen"], "review-recipe")
        self.assertEqual(c["curation"]["reproduction"], "unattempted")
        c["curation"]["artifact"] = "restricted"
        self.assertIn("weight manifest (restricted)", screen(c)["missing"])
        del c["links"]["Weights"]
        self.assertIn("Weights", screen(c)["missing"])
        c["type"] = "Swarm"
        self.assertEqual(screen(c)["missing"], [])
        del c["links"]["Evaluation"]
        self.assertEqual(screen(c)["missing"], ["Evaluation"])

    def test_blocked_and_incomplete(self):
        c = fixture()
        r = attempt(c)
        r["evidence"]["trials"].pop()
        self.assertEqual(assess(r), "inconclusive")
        del r["review"]
        r.update(kind="blocked", evidence={"reason":"No access"})
        annotate([c], [r])
        self.assertEqual(c["curation"]["reproduction"], "blocked")
        self.assertEqual(c["reproduction_report"]["attempts"][0]["evidence"]["reason"], "No access")

    def test_no_promotion_without_review_and_behavior(self):
        for key in ("matches_target", "independent", "verified_log", "real_execution", "criterion_predeclared"):
            r = attempt(fixture())
            r["review"][key] = False
            self.assertEqual(assess(r), "inconclusive")
        for change in (lambda r: r.update(outcome="reproduced"),
                       lambda r: r["review"].update(reviewer="Runner"),
                       lambda r: r["configuration"].update(minimum_hits=0),
                       lambda r: r["evidence"].update(trials=[]),
                       lambda r: r["evidence"].update(sha256=""),
                       lambda r: r["evidence"]["trials"][0].update(hit="true"),
                       lambda r: r["evidence"]["trials"][0].update(case="1"),
                       lambda r: r["evidence"]["trials"][0].pop("observation")):
            r = attempt(fixture())
            change(r)
            with self.assertRaises(ValueError):
                assess(r)

    def test_conflict_and_changed_target(self):
        c = fixture()
        first = attempt(c)
        second = copy.deepcopy(first)
        second["id"] = "second"
        second["evidence"]["trials"][1].update(hit=False, observation="green")
        self.assertEqual(assess(second), "not-reproduced")
        annotate([c], [first, second])
        self.assertEqual(c["curation"]["reproduction"], "mixed")
        c["behavior"] = "Different claim"
        annotate([c], [first])
        self.assertEqual(c["curation"]["reproduction"], "stale")
        self.assertFalse(c["reproduction_report"]["attempts"][0]["current"])
        with self.assertRaises(ValueError):
            annotate([c], [first, first])
        with self.assertRaises(ValueError):
            annotate([], [first])

    def test_both_catalog_formats_and_escaped_page(self):
        c, sibling = fixture(), fixture()
        sibling["id"] = "sibling"
        cards = [c, sibling]
        annotate(cards, [attempt(c)])
        packed = pack(cards, {}, ([], {"toy":[], "sibling":[]}))
        self.assertEqual([json.loads(packed["strings"][n])["reproduction"] for n in packed["curation"]],
                         ["reproduced", "unattempted"])
        with tempfile.TemporaryDirectory() as tmp, patch.object(agent_pages, "QUESTIONS", {}):
            root = Path(tmp)
            agent_pages.publish(root, cards, [])
            full = json.loads((root / "api/v1/catalog.json").read_text())["cards"]
            self.assertEqual(full[0]["reproduction_report"]["attempts"][0]["outcome"], "reproduced")
            self.assertEqual(len(full), 2)
            html = (root / "organisms/toy/index.html").read_text()
            self.assertIn("&lt;example&gt;", html)
            self.assertNotIn("<example>", html)
