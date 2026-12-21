import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from deploy_gate import BOT, ROOT, changed, needs_vercel

GATE = ROOT / "scripts/deploy_gate.py"


class DeployGate(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        self.git("init", "--quiet", "--initial-branch", "main")
        self.write("main", {"cards/a.json": "{}", "service/catalog.js": "one", "popularity.json": "{}"})

    def git(self, *args):
        identity = ["-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *identity, *args], cwd=self.repo, check=True, capture_output=True)

    def write(self, branch, files):
        for name, text in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "Change " + branch)

    def merge(self, branch, files):
        """Merge a branch into main with a merge commit, as the automated merge and GitHub do."""
        self.git("switch", "--quiet", "-c", branch)
        self.write(branch, files)
        self.git("switch", "--quiet", "main")
        self.git("merge", "--quiet", "--no-ff", "-m", "Merge " + branch, branch)

    def decide(self, event, actor):
        """Run the script as the workflow step does and return what it wrote."""
        output, summary = self.repo / ".output", self.repo / ".summary"
        output.write_text("")
        env = dict(os.environ, GITHUB_EVENT_NAME=event, GITHUB_ACTOR=actor, GITHUB_OUTPUT=str(output), GITHUB_STEP_SUMMARY=str(summary))
        # The script reads the repository it lives in, so run a copy placed inside the fixture.
        copy = self.repo / "scripts/deploy_gate.py"
        copy.parent.mkdir(exist_ok=True)
        copy.write_text(GATE.read_text())
        subprocess.run([sys.executable, str(copy)], env=env, check=True)
        return output.read_text().strip()

    def test_automated_data_merges_skip(self):
        self.merge("discovery/1-1", {"cards/b.json": "{}"})
        self.assertEqual(changed(self.repo), ["cards/b.json"])
        self.assertEqual(self.decide("workflow_dispatch", BOT), "deploy=false")
        self.merge("refresh/2-1", {"popularity.json": '{"updated": "x"}'})
        self.assertEqual(self.decide("workflow_dispatch", BOT), "deploy=false")

    def test_service_changes_always_deploy(self):
        self.merge("fix-search", {"service/catalog.js": "two"})
        self.assertEqual(changed(self.repo), ["service/catalog.js"])
        for event, actor in (("push", "williamcodes"), ("workflow_dispatch", "williamcodes"), ("workflow_dispatch", BOT), ("push", BOT)):
            self.assertEqual(self.decide(event, actor), "deploy=true")
        self.merge("mixed", {"cards/c.json": "{}", "service/api/new.js": "x"})
        self.assertEqual(self.decide("workflow_dispatch", BOT), "deploy=true")

    def test_people_always_deploy(self):
        self.merge("card-pages", {"cards/d.json": "{}", "app.js": "x"})
        for event, actor in (("push", "williamcodes"), ("workflow_dispatch", "williamcodes"), ("push", BOT), ("workflow_dispatch", "dependabot[bot]")):
            self.assertEqual(self.decide(event, actor), "deploy=true")

    def test_unknown_changes_deploy(self):
        self.assertTrue(needs_vercel("workflow_dispatch", BOT, None))
        self.assertFalse(needs_vercel("workflow_dispatch", BOT, []))
        self.assertFalse(needs_vercel("workflow_dispatch", BOT, ["services/x.js", "docs/service/notes.md", "service"]))
        lone = tempfile.TemporaryDirectory()
        self.addCleanup(lone.cleanup)
        self.repo = Path(lone.name)
        self.git("init", "--quiet", "--initial-branch", "main")
        self.write("main", {"cards/a.json": "{}"})
        self.assertIsNone(changed(self.repo))
        self.assertEqual(self.decide("workflow_dispatch", BOT), "deploy=true")


if __name__ == "__main__":
    unittest.main()
