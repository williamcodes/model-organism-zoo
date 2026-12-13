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
from curation import derive
from guard import critique, reserve
from ingest import expand


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = catalog()

    def test_migration(self):
        data = json.loads((ROOT/"_site/api/v1/catalog.json").read_text())
        self.assertEqual(len(self.cards),len(data["cards"]))
        for source,row in zip(self.cards,data["cards"]):
            for k,v in source.items():
                self.assertEqual(v,row[k])
            if source["version"]!="2.0":
                self.assertEqual(derive(source),row["curation"])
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
