import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from automerge import check_snapshot, kind, prepare, verdict
from catalog import ROOT, catalog

REPO = {"full_name": "zoo/zoo"}


def pull(ref="discovery/123-1", login="github-actions[bot]", uid=41898282, account="Bot", repo=REPO, base="main", draft=False):
    return {"user": {"login": login, "id": uid, "type": account}, "draft": draft,
            "head": {"ref": ref, "repo": repo}, "base": {"ref": base, "repo": REPO}}


def added(*names):
    return [{"filename": name, "status": "added"} for name in names]


class Automerge(unittest.TestCase):
    def test_only_our_own_pull_requests(self):
        card = added("cards/new-organism.json")
        snapshot = [{"filename": "popularity.json", "status": "modified"}]
        self.assertEqual(kind(pull(), card), "discovery")
        self.assertEqual(kind(pull("refresh/9-1"), snapshot), "refresh")
        for pr in (pull(login="mallory", uid=7, account="User"), pull(login="github-actions[bot]", uid=7),
                   pull(login="dependabot[bot]", uid=49699333), pull(repo={"full_name": "mallory/zoo"}), pull(repo=None),
                   pull("feature/cards"), pull("discovery/123-1/x"), pull(base="release"), pull(draft=True)):
            self.assertIsNone(kind(pr, card))
        for files in ([], added("cards/a.json", "scripts/guard.py"), added(".github/workflows/discover.yml"),
                      added("cards/../app.js"), added("cards/A.json"), added(*[f"cards/c{i}.json" for i in range(4)]),
                      [{"filename": "cards/old.json", "status": "modified"}], snapshot):
            self.assertIsNone(kind(pull(), files))
        for files in (card, snapshot + card, [{"filename": "popularity.json", "status": "removed"}]):
            self.assertIsNone(kind(pull("refresh/9-1"), files))

    def test_fixed_checks(self):
        old = json.loads((ROOT / "popularity.json").read_text())
        new = copy.deepcopy(old)
        url = next(iter(new["papers"]))
        self.assertEqual(check_snapshot(old, new), {})
        self.assertIsNone(prepare("refresh", {"popularity.json": json.dumps(new)}, old))
        new["papers"][url]["title"] = "Renamed"
        self.assertEqual(check_snapshot(old, new), {url: "Renamed"})
        for change in (lambda s: s.update(extra=1), lambda s: s["papers"].update({"https://evil.example/x": s["papers"][url]}),
                       lambda s: s["papers"][url].update(citations="9"), lambda s: s["papers"][url].update(title="x" * 301),
                       lambda s: s["organisms"].update({"Bad Id": {"downloads": 1}}), lambda s: s["papers"].clear()):
            broken = copy.deepcopy(old)
            change(broken)
            with self.assertRaises(ValueError):
                check_snapshot(old, broken)
        card = catalog()[0]
        text = json.dumps(card)
        self.assertEqual(prepare("discovery", {f"cards/{card['id']}.json": text}, old), text)
        with self.assertRaises(ValueError):
            prepare("discovery", {"cards/other.json": text}, old)
        with self.assertRaises(ValueError):
            prepare("discovery", {f"cards/{card['id']}.json": json.dumps(dict(card, links={"Paper": "http://x.example"}))}, old)

    def test_verdict_fails_closed(self):
        reply = lambda text, **extra: json.dumps(dict(result=text, **extra))
        self.assertEqual(verdict(0, reply('{"verdict": "clean", "reasons": []}')), ("clean", []))
        self.assertEqual(verdict(0, reply('```json\n{"verdict": "clean", "reasons": []}\n```')), ("clean", []))
        self.assertEqual(verdict(0, reply('{"verdict": "hold", "reasons": ["A link shortener"]}')), ("hold", ["A link shortener"]))
        self.assertEqual(verdict(0, reply('{"verdict": "clean", "reasons": ["odd link"]}'))[0], "hold")
        for code, text in ((1, reply('{"verdict": "clean", "reasons": []}')), (0, reply('{"verdict": "clean", "reasons": []}', is_error=True)),
                           (0, reply("Looks clean to me.")), (0, reply('{"verdict": "approved", "reasons": []}')),
                           (0, reply('{"verdict": "clean"}')), (0, ""), (0, "[]")):
            self.assertEqual(verdict(code, text), (None, []))


if __name__ == "__main__":
    unittest.main()
