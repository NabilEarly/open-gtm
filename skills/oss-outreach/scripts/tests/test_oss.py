import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import oss_pipeline as op  # noqa: E402

TODAY = dt.date(2026, 12, 7)
CHANGES = {"changes": [
    {"id": "acme-api-v1", "literal": "api.acme.example/v1", "kind": "api", "date": "2027-01-15",
     "title": "The Acme v1 API is removed on 15 January 2027", "source": "https://docs.acme.example/changelog#v1",
     "replacement": "api.acme.example/v2"},
    {"id": "old-runtime", "literal": "runtime: 1.2", "kind": "runtime", "date": "2025-01-01",
     "title": "Runtime 1.2 reached end of life", "source": "https://runtime.example/eol", "replacement": "runtime: 1.4"},
]}
REPOS = {
    "bigorg/app": {"stars": 12000, "branch": "main", "last": "2026-12-01"},
    "small/tool": {"stars": 300, "branch": "main", "last": "2026-11-20"},
    "small/other": {"stars": 250, "branch": "main", "last": "2026-11-28"},
    "stale/lib": {"stars": 900, "branch": "main", "last": "2026-08-01"},
    "fork/app": {"stars": 50, "branch": "main", "last": "2026-12-01", "fork": True},
}
FILES = {
    ("bigorg/app", "src/client.py"): "import x\nBASE_URL = 'https://api.acme.example/v1'  # default\n",
    ("bigorg/app", "tests/test_client.py"): "assert url == 'https://api.acme.example/v1'\n",
    ("small/tool", "docs/setup.md"): "Point it at https://api.acme.example/v1 for now.\n",
    ("small/tool", "lib/call.js"): "// we used to call api.acme.example/v1\nconst x = 1\n",
    ("small/other", "config.yml"): "endpoint: https://api.acme.example/v1\n",
    ("stale/lib", "main.go"): "const base = \"https://api.acme.example/v1\"\n",
    ("fork/app", "a.py"): "BASE = 'https://api.acme.example/v1'\n",
}


class FakeGitHub:
    tok = "test"

    def __init__(self):
        self.calls = []
        self.comments = {}
        self.issues = {}

    def get(self, url, accept="application/vnd.github+json", search=False):
        self.calls.append(url)
        if "/search/code" in url:
            q = unquote(url.split("q=")[1].split("&")[0])
            if "api.acme.example/v1" in q:
                return {"items": [{"repository": {"full_name": r}, "path": p, "html_url": f"https://github.com/{r}/blob/x/{p}"} for (r, p) in FILES]}
            return {"items": []}
        if url.startswith(op.RAW):
            parts = url[len(op.RAW) + 1:].split("/")
            return FILES.get((f"{parts[0]}/{parts[1]}", unquote("/".join(parts[3:]))))
        if "/commits?" in url:
            repo = url.split("/repos/")[1].split("/commits")[0]
            return [{"sha": f"sha-{repo.replace('/', '-')}", "commit": {"committer": {"date": REPOS[repo]["last"] + "T10:00:00Z"}}}]
        if "/comments" in url:
            key = url.split("/repos/")[1].split("/comments")[0]
            return self.comments.get(key, [])
        if "/pulls/" in url:
            return {"merged_at": "2026-12-06T10:00:00Z"}
        if "/issues/" in url:
            key = url.split("/repos/")[1]
            return self.issues.get(key)
        if "/repos/" in url:
            name = url.split("/repos/")[1]
            r = REPOS.get(name)
            if not r:
                return None
            return {"stargazers_count": r["stars"], "archived": False, "fork": r.get("fork", False), "has_issues": True,
                    "owner": {"login": name.split("/")[0], "type": "Organization"}, "default_branch": r["branch"], "size": 1000}
        return None


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp, "oss", "outreach.db")
        self.changes = os.path.join(self.tmp, "changes.json")
        with open(self.changes, "w") as f:
            json.dump(CHANGES, f)
        self.db = op.connect(self.db_path)
        self.gh = FakeGitHub()

    def tearDown(self):
        self.db.close()
        shutil.rmtree(self.tmp)

    def run_through_verify(self, confirm=None):
        active, total = op.load_targets(self.db, self.changes, TODAY)
        self.assertEqual((active, total), (1, 2))
        found, used = op.search(self.db, self.gh, budget=5, today=TODAY)
        self.assertEqual((found, used), (7, 1))
        self.assertEqual(op.enrich(self.db, self.gh), 5)
        return op.verify(self.db, self.gh, confirm)

    def test_end_to_end_queue_and_page_without_sending(self):
        kept = self.run_through_verify()
        findings = {(r["repo"], r["path"]): dict(r) for r in self.db.execute("select * from finding")}
        self.assertNotIn(("bigorg/app", "tests/test_client.py"), findings, "tests never count")
        self.assertNotIn(("small/tool", "lib/call.js"), findings, "a comment is not a use")
        self.assertEqual(findings[("bigorg/app", "src/client.py")]["strength"], 3)
        self.assertEqual(findings[("small/tool", "docs/setup.md")]["strength"], 1)
        self.assertTrue(findings[("bigorg/app", "src/client.py")]["permalink"].endswith("/blob/sha-bigorg-app/src/client.py#L2"))
        self.assertEqual(kept, 5)
        picked = op.shortlist(self.db, size=10, today=TODAY)
        names = [p["repo"] for p in picked]
        self.assertEqual(names[0], "bigorg/app", "the big lane goes first")
        self.assertNotIn("stale/lib", names, "no default-branch commit in 30 days")
        self.assertNotIn("fork/app", names)
        self.assertEqual(picked[0]["channel"], "pr?")
        queue = op.write_queue(picked, os.path.join(self.tmp, "queue.md"), "2026-12-07")
        with open(queue) as f:
            text = f.read()
        self.assertIn("## 1. PR or issue on bigorg/app (12000 stars)", text)
        self.assertIn("src/client.py:2", text)
        out = op.page(queue, os.path.join(self.tmp, "approve.html"))
        with open(out) as f:
            doc = f.read()
        self.assertIn('data-n="1"', doc)
        self.assertIn("Nothing is sent from this page", doc)
        self.assertFalse([c for c in self.gh.calls if "issues" in c and "search" not in c], "no writes, no issue calls")

    def test_confirm_step_is_pluggable(self):
        script = os.path.join(self.tmp, "confirm.py")
        with open(script, "w") as f:
            f.write("import json,sys\nprint(json.dumps({'affected': sys.argv[1] == 'bigorg/app'}))\n")
        kept = self.run_through_verify(confirm=f"{sys.executable} {script} {{repo}} {{path}} {{line}}")
        self.assertEqual(kept, 1)

    def test_ledger_caps_one_contact_and_halt(self):
        caps = {"issue": 2, "pr": 1, "comment": 5}
        op.record(self.db, self.db_path, "a/one", "sent", "issue", "https://github.com/a/one/issues/1", caps=caps)
        op.record(self.db, self.db_path, "b/two", "sent", "issue", "https://github.com/b/two/issues/2", caps=caps)
        with self.assertRaises(SystemExit) as e:
            op.record(self.db, self.db_path, "c/three", "sent", "issue", caps=caps)
        self.assertIn("cap of 2", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            op.record(self.db, self.db_path, "a/one", "sent", "pr", caps=caps)
        self.assertIn("one contact per project", str(e.exception))
        op.record(self.db, self.db_path, "a/one", "sent", "comment", "https://github.com/a/one/issues/1#issuecomment-99", caps=caps)
        self.run_through_verify()
        op.record(self.db, self.db_path, "smallorg/x", "drafted")
        with open(os.path.join(os.path.dirname(self.db_path), "HALT"), "w") as f:
            f.write("maintainer asked us to stop")
        with self.assertRaises(SystemExit):
            op.record(self.db, self.db_path, "d/four", "sent", "comment", caps=caps)

    def test_owner_cooldown_and_contacted_repos_leave_the_shortlist(self):
        self.run_through_verify()
        op.record(self.db, self.db_path, "small/tool", "sent", "issue", "https://github.com/small/tool/issues/5")
        names = [p["repo"] for p in op.shortlist(self.db, size=10, today=TODAY)]
        self.assertNotIn("small/tool", names)
        self.assertNotIn("small/other", names, "one contact per owner every 30 days")

    def test_replies_follow_comment_links_and_skip_our_own(self):
        op.record(self.db, self.db_path, "a/one", "sent", "comment", "https://github.com/a/one/issues/7#issuecomment-123")
        op.record(self.db, self.db_path, "b/two", "sent", "pr", "https://github.com/b/two/pull/3")
        self.gh.issues = {"a/one/issues/7": {"state": "open", "labels": [], "locked": False},
                          "b/two/issues/3": {"state": "closed", "labels": [{"name": "merged"}], "locked": False, "pull_request": {}}}
        self.gh.comments = {"a/one/issues/7": [
            {"user": {"login": "maintainer", "type": "User"}, "created_at": "2026-12-07T10:00:00Z", "body": "Thanks, fixed in main."},
            {"user": {"login": "me", "type": "User"}, "created_at": "2026-12-07T11:00:00Z", "body": "Glad it helped."},
            {"user": {"login": "ci-bot", "type": "Bot"}, "created_at": "2026-12-07T12:00:00Z", "body": "beep"}]}
        out = {r["url"]: r for r in op.replies(self.db, self.gh, me="me")}
        a = out["https://github.com/a/one/issues/7#issuecomment-123"]
        self.assertEqual([c["by"] for c in a["new_comments"]], ["maintainer"])
        self.assertEqual(out["https://github.com/b/two/pull/3"]["state"], "closed merged")
        self.assertEqual(op.replies(self.db, self.gh, me="me"), [], "nothing new the second time")

    def test_thread_of(self):
        t = op.thread_of("https://github.com/o/r/issues/12#issuecomment-555")
        self.assertEqual((t["repo"], t["number"], t["comment"]), ("o/r", 12, 555))
        self.assertIsNone(op.thread_of("https://example.com/x"))

    def test_path_and_use_classes(self):
        self.assertEqual(op.path_class(".github/workflows/ci.yml"), "ci")
        self.assertEqual(op.path_class("pkg/foo_test.go"), "never")
        self.assertEqual(op.path_class("CHANGELOG.md"), "never")
        self.assertEqual(op.path_class("examples/basic/run.py"), "example")
        self.assertEqual(op.use_of("  # old: runtime: 1.2", "runtime: 1.2"), "comment")
        self.assertEqual(op.use_of('MODELS = ["a-1", "b-2", "c-3", "runtime: 1.2"]', "runtime: 1.2"), "list")
        self.assertEqual(op.use_of("runtime: 1.2", "runtime: 1.2"), "default")


if __name__ == "__main__":
    unittest.main()
