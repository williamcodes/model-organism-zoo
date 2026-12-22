import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from benchmark import load, prepare, score
from catalog import ROOT, catalog, validate
from collect import collect, canonical
from curation import derive, observations
from guard import critique, reserve
from ingest import expand
from evidence_check import inspect, review
from inventory import endpoint


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = catalog()

    def test_migration(self):
        data = json.loads((ROOT/"_site/api/v1/catalog.json").read_text())
        self.assertEqual(len(self.cards),len(data["cards"]))
        inventory = json.loads((ROOT/"research/inventory.json").read_text())
        for source,row in zip(self.cards,data["cards"]):
            for k,v in source.items():
                if k!="curation":
                    self.assertEqual(v,row[k])
            if source["version"]!="2.0":
                expected = dict(source,curation=derive(source))
                observations(expected,inventory)
                # The build adds these two after derivation. test_reproduction.py covers them.
                built = {k:v for k,v in row["curation"].items() if k not in ("reproduction","prescreen")}
                self.assertEqual(expected["curation"],built)
                self.assertNotEqual(row["curation"]["replication"],"independent")
        self.assertEqual(len({c["id"] for c in self.cards}),len(self.cards))

    def test_review_boundary(self):
        c = copy.deepcopy(self.cards[0])
        c.update(version="2.0",added="2026-12-13",curation=derive(c))
        validate(c)
        c["curation"]["compute"]="multi-gpu"
        with self.assertRaises(ValueError):
            validate(c)
        c["curation"]["review"]="human-reviewed"
        with self.assertRaises(ValueError):
            validate(c)

    def test_budgets(self):
        runs = [dict(id=1,run_attempt=2),dict(id=2,run_attempt=1)]
        self.assertEqual(reserve(runs,2,15),15)
        for key,limit in [(2,14),(3,15),(2,0)]:
            with self.assertRaises(ValueError):
                reserve(runs,key,limit)

    def test_collector(self):
        paper = "https://arxiv.org/abs/2405.05466"
        pending = "https://huggingface.co/team/agent-collusion"
        code = "https://github.com/team/project"
        def read(url):
            if url==paper:
                return code
            if url==code:
                return "fixture"
            if "export.arxiv" in url:
                return '<feed><entry><id>http://arxiv.org/abs/2405.05466v2</id><title>Model organism</title></entry></feed>'
            if "daily_papers" in url:
                return json.dumps([{"paper":{"id":"2405.05466","title":"Model organism"}}])
            if "api/models" in url:
                return '[{"id":"team/agent-collusion"}]'
            if "api.github" in url:
                return '{"items":[{"html_url":"https://github.com/x/y","full_name":"other","description":""}]}'
            if "lesswrong" in url:
                return '<rss><item><link>https://www.lesswrong.com/a</link><title>Swarm</title></item></rss>'
            if "anthropic" in url:
                return '<a href="/research/one">Alignment faking</a>'
            raise OSError("offline")
        args = ("2026-12-10",[{"name":"Fixture","links":{"Paper":paper}}],[{"links":{"Weights":pending}}],read)
        state = collect({},*args)
        self.assertEqual(state,collect({},*args))
        rows = state["candidates"]
        self.assertEqual(rows[paper]["sources"],["arxiv","catalog","hf-papers"])
        self.assertEqual(rows[paper]["reason"],"published")
        self.assertEqual(rows[pending]["reason"],"pending")
        self.assertEqual(rows["https://github.com/x/y"]["reason"],"no topic signal")
        self.assertEqual(state["artifact_checks"][code]["status"],"retrieved")
        self.assertIn("incomplete",{r["status"] for r in state["runs"][0]["coverage"]})
        self.assertEqual(canonical("https://arxiv.org/pdf/2405.05466v2.pdf"),paper)
        collect(state,"2026-12-11",*args[1:])
        self.assertEqual(rows[paper]["checked"],"2026-12-11")

    def test_proposals(self):
        for path in (ROOT/"research/proposals").glob("*.json"):
            manifest = json.loads(path.read_text())
            rows = list(expand(manifest))
            cited = set(manifest["consulted"])
            self.assertFalse(critique(rows,[],cited))
            self.assertTrue(critique(rows,rows,cited))
            self.assertTrue(critique(rows,[],set()))

    def test_evidence_check(self):
        card = copy.deepcopy(self.cards[0])
        text = card["behavior"]+" "+card["evidence"]
        citation = {"locator":"abstract","excerpt":text[:80]}
        self.assertFalse(inspect(card,citation,lambda _:text))
        self.assertTrue(inspect(card,citation,lambda _:"unrelated"))
        card["evidence"] += " A result of 93.126%."
        self.assertIn("percentage missing from primary page",inspect(card,citation,lambda _:text))

    def test_a_held_card_does_not_block_the_others(self):
        good, bad = copy.deepcopy(self.cards[0]), copy.deepcopy(self.cards[1])
        text = good["behavior"]+" "+good["evidence"]
        paper = good["links"]["Paper"]
        listed = [{"url":"https://github.com/x/y","locator":"README","excerpt":"text that is on another page"},
                  {"url":paper,"locator":"abstract","excerpt":text[:80]}]
        sources = [paper,bad["links"]["Paper"]]
        clean, held = review([bad,good],[],sources,{good["id"]:listed},lambda _:text)
        self.assertEqual([c["id"] for c in clean],[good["id"]])
        self.assertEqual(list(held),[bad["id"]])
        clean, held = review([good],self.cards,sources,{good["id"]:listed},lambda _:text)
        self.assertFalse(clean)
        self.assertTrue(held)

    def test_inventory(self):
        api,path,kind = endpoint("https://huggingface.co/team/run/tree/rev/a/b")
        self.assertEqual((api,path,kind),("https://huggingface.co/api/models/team/run/revision/rev","a/b","tree"))
        self.assertIsNone(endpoint("https://huggingface.co/collections/team/release"))
        data = json.loads((ROOT/"_site/api/v1/catalog.json").read_text())
        groups = json.loads((ROOT/"_site/api/v1/questions.json").read_text())
        self.assertEqual(len(groups),5)
        by_id = {c["id"]:c for c in data["cards"]}
        for group in data["families"].values():
            info = group["comparison"]
            if info["listed"]:
                self.assertEqual(by_id[info["start"]]["curation"]["artifact"],"files-listed")
        self.assertTrue(all(c["curation"]["compute"]=="unknown" for c in data["cards"]
                            if c["id"].startswith("lottery-") and "-student-" in c["id"] and c["version"]!="2.0"))

    def test_history(self):
        gold = load("history.json")
        rows = [{"paper":p,"artifacts":a} for p,a in gold["papers"].items()]
        result = score(gold,dict(rows=rows,usd=0,errors=[],review_minutes=1))
        self.assertEqual(result["swarm_recall"],1)
        self.assertEqual(result["artifact_recall"],1)
        self.assertEqual(sum(x["total"] for x in result["years"].values()),77)

    def test_benchmark(self):
        gold = load("gold.json")
        a = score(gold,load("A.json"))
        self.assertEqual((a["precision"],a["recall"],a["duplicates"],a["errors"]),(.5,.125,1,1))
        self.assertEqual(score(gold,load("B.json"))["artifact_recall"],1)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"round"
            prepare(folder)
            self.assertEqual(set(json.loads((folder/"private-key.json").read_text()).values()),{"sonnet","opus"})
            packet = json.loads((folder/"inputs/papers.json").read_text())
            self.assertEqual(len(packet),12)
            self.assertTrue(all(set(x)=={"url","title","abstract"} and x["abstract"] for x in packet))


if __name__=="__main__":
    unittest.main()
