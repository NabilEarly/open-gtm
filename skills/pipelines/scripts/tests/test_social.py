import contextlib
import http.server
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import social  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(HERE))
EXAMPLE = os.path.join(SKILL, "examples", "ledgerloop-social")
DAY = "2026-12-08"


def run(root, now, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = social.main(["--root", root, "--now", now] + list(args))
    return code, out.getvalue()


class SocialTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "gtm")
        shutil.copytree(EXAMPLE, os.path.join(self.root, "social"))
        with open(os.path.join(self.root, "social", "notes.md"), "w") as f:
            f.write("Publishing: stopped (until the approver says to start)\n\n# Social notes\n")
        self.day_path = os.path.join(self.root, "social", "days", DAY + ".md")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def text(self):
        with open(self.day_path) as f:
            return f.read()

    def edit(self, old, new):
        text = self.text()
        self.assertIn(old, text)
        with open(self.day_path, "w") as f:
            f.write(text.replace(old, new, 1))

    def sha_of(self, n, site, now="2026-12-08T10:02"):
        code, out = run(self.root, now, "text", DAY, str(n), site)
        self.assertEqual(code, 0)
        return [l for l in out.splitlines() if l.startswith("sha: ")][0][5:]

    def ready(self):
        self.assertEqual(run(self.root, "2026-12-08T08:00", "sign", DAY, "1", "send 1")[0], 0)
        self.assertEqual(run(self.root, "2026-12-08T08:00", "restart", "start publishing")[0], 0)
        self.assertEqual(run(self.root, "2026-12-08T10:02", "lock", "acquire", "publish", "r1")[0], 0)

    def test_worked_example_passes_check(self):
        code, out = run(self.root, "2026-12-08T07:30", "check", DAY)
        self.assertEqual(code, 0, out)

    def test_check_catches_content_problems(self):
        self.edit("Our count of 18,400", "Huge news! " + chr(0x2014) + " #invoicing tomorrow ledgerloop.example our count of 18,400")
        code, out = run(self.root, "2026-12-08T07:30", "check", DAY)
        self.assertEqual(code, 1)
        for needle in ("em dash", "hashtag", "exclamation", "tomorrow", "bare 'ledgerloop.example'"):
            self.assertIn(needle, out)

    def test_untagged_link_and_length(self):
        self.edit("https://ledgerloop.example/go/x-payment-days", "https://ledgerloop.example/data/payment-days")
        self.edit("Our count of", "x" * 200 + " Our count of")
        code, out = run(self.root, "2026-12-08T07:30", "check", DAY)
        self.assertEqual(code, 1)
        self.assertIn("untagged link", out)
        self.assertIn("by X's count", out)

    def test_x_weight_counts_links_as_23(self):
        self.assertEqual(social.x_weight("a https://example.com/" + "b" * 80), 2 + 23)
        self.assertEqual(social.x_weight(chr(0x4E00) * 3), 6)

    def test_stale_sign_off_after_an_edit(self):
        self.ready()
        code, out = run(self.root, "2026-12-08T10:02", "next", "--run", "r1")
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["signedOff"])
        self.edit("The table by size:", "The full table by size:")
        code, out = run(self.root, "2026-12-08T10:02", "next", "--run", "r1")
        self.assertEqual(code, 3)
        self.assertIn("stale", out)
        code, out = run(self.root, "2026-12-08T10:02", "status")
        self.assertIn("stale sign-off", out)

    def test_image_bytes_are_part_of_the_sign_off(self):
        img = os.path.join(self.root, "social", "img")
        os.makedirs(img)
        with open(os.path.join(img, "a.png"), "wb") as f:
            f.write(b"one")
        self.edit("Image: none", "Image: img/a.png")
        self.ready()
        self.assertTrue(json.loads(run(self.root, "2026-12-08T10:02", "next", "--run", "r1")[1])["signedOff"])
        with open(os.path.join(img, "a.png"), "wb") as f:
            f.write(b"two")
        self.assertEqual(run(self.root, "2026-12-08T10:02", "next", "--run", "r1")[0], 3)

    def test_publishing_stopped_and_slot_not_due(self):
        run(self.root, "2026-12-08T08:00", "sign", DAY, "1", "send 1")
        self.assertEqual(run(self.root, "2026-12-08T10:02", "next", "--run", "r1")[0], 10)
        run(self.root, "2026-12-08T08:00", "restart", "go")
        self.assertEqual(run(self.root, "2026-12-08T09:30", "next", "--run", "r1")[0], 3)
        self.assertEqual(run(self.root, "2026-12-08T09:51", "next", "--run", "r1")[0], 0)

    def test_gate_refuses_a_double_click(self):
        self.ready()
        sha = self.sha_of(1, "x")
        code, out = run(self.root, "2026-12-08T10:02", "gate", DAY, "1", "x", sha, "r1")
        self.assertEqual(code, 0, out)
        code, out = run(self.root, "2026-12-08T10:03", "gate", DAY, "1", "x", sha, "r1")
        self.assertEqual(code, 4)
        self.assertIn("NO CLICK", out)

    def test_gate_refuses_wrong_text_and_a_run_without_the_lock(self):
        self.ready()
        code, out = run(self.root, "2026-12-08T10:02", "gate", DAY, "1", "x", "000000000000", "r1")
        self.assertEqual(code, 4)
        self.assertIn("not the signed-off text", out)
        code, out = run(self.root, "2026-12-08T10:02", "gate", DAY, "1", "x", self.sha_of(1, "x"), "r2")
        self.assertEqual(code, 4)
        self.assertIn("publish lock", out)

    def test_ledger_outranks_the_file(self):
        self.ready()
        run(self.root, "2026-12-08T10:02", "gate", DAY, "1", "x", self.sha_of(1, "x"), "r1")
        self.edit("X: posting (run r1, 2026-12-08 10:02)", "X: queued")
        code, out = run(self.root, "2026-12-08T10:05", "next", "--run", "r1")
        self.assertEqual(json.loads(out)["x"]["state"], "posting")
        code, out = run(self.root, "2026-12-08T10:05", "gate", DAY, "1", "x", self.sha_of(1, "x"), "r1")
        self.assertEqual(code, 4)

    def test_compare_and_set(self):
        self.ready()
        run(self.root, "2026-12-08T10:02", "gate", DAY, "1", "x", self.sha_of(1, "x"), "r1")
        code, out = run(self.root, "2026-12-08T10:03", "set", DAY, "1", "x", "live", "--expect", "queued", "url")
        self.assertEqual(code, 4)
        code, out = run(self.root, "2026-12-08T10:03", "set", DAY, "1", "x", "queued", "--expect", "posting", "--id", "r2")
        self.assertEqual(code, 4)
        code, out = run(self.root, "2026-12-08T10:03", "set", DAY, "1", "x", "live", "--expect", "posting,unconfirmed", "https://x.com/a/status/1")
        self.assertEqual(code, 0, out)
        self.assertIn("X: live https://x.com/a/status/1", self.text())
        code, out = run(self.root, "2026-12-08T10:04", "set", DAY, "1", "x", "queued", "--expect", "live")
        self.assertEqual(code, 4)

    def test_release_lets_the_same_run_try_again(self):
        self.ready()
        sha = self.sha_of(1, "x")
        run(self.root, "2026-12-08T10:02", "gate", DAY, "1", "x", sha, "r1")
        code, out = run(self.root, "2026-12-08T10:03", "set", DAY, "1", "x", "queued", "--expect", "posting", "--id", "r1")
        self.assertEqual(code, 0, out)
        self.assertEqual(run(self.root, "2026-12-08T10:04", "gate", DAY, "1", "x", sha, "r1")[0], 0)

    def test_restart_refuses_while_a_click_is_unsettled(self):
        self.ready()
        run(self.root, "2026-12-08T10:02", "gate", DAY, "1", "x", self.sha_of(1, "x"), "r1")
        run(self.root, "2026-12-08T10:03", "stop", "could not confirm")
        code, out = run(self.root, "2026-12-08T10:10", "restart", "go again")
        self.assertEqual(code, 4)
        self.assertIn("settle", out)

    def test_other_runs_wait_for_the_gap(self):
        self.ready()
        run(self.root, "2026-12-08T08:00", "sign", DAY, "2", "send 2")
        run(self.root, "2026-12-08T10:02", "gate", DAY, "1", "x", self.sha_of(1, "x"), "r1")
        run(self.root, "2026-12-08T10:03", "set", DAY, "1", "x", "live", "--expect", "posting", "u")
        run(self.root, "2026-12-08T10:04", "set", DAY, "1", "li", "skipped", "--expect", "queued", "test")
        code, out = run(self.root, "2026-12-08T13:01", "next", "--run", "r2")
        self.assertEqual(code, 0, out)
        code, out = run(self.root, "2026-12-08T11:00", "next", "--run", "r2")
        self.assertEqual(code, 3)
        self.assertIn("waits until", out)

    def test_lock_takeover_and_owner(self):
        self.assertEqual(run(self.root, "2026-12-08T10:00", "lock", "acquire", "publish", "a")[0], 0)
        self.assertEqual(run(self.root, "2026-12-08T10:10", "lock", "acquire", "publish", "b")[0], 6)
        code, out = run(self.root, "2026-12-08T10:31", "lock", "acquire", "publish", "b")
        self.assertEqual(code, 0)
        self.assertIn("took over", out)
        self.assertEqual(run(self.root, "2026-12-08T10:32", "lock", "release", "publish", "a")[0], 7)
        self.assertEqual(run(self.root, "2026-12-08T10:32", "lock", "release", "publish", "b")[0], 0)

    def test_expire_and_carry_over(self):
        run(self.root, "2026-12-08T08:00", "sign", DAY, "1", "send 1")
        code, out = run(self.root, "2026-12-09T07:15", "expire")
        data = json.loads(out)
        self.assertEqual([c["n"] for c in data["carryOver"]], [1])
        self.assertEqual(data["newPostsToday"], 2)
        code, out = run(self.root, "2026-12-11T07:15", "expire")
        data = json.loads(out)
        self.assertEqual(data["carryOver"], [])
        self.assertIn("2026-12-08 #1 X", data["expired"])
        self.assertIn("X: expired", self.text())

    def test_drop_and_sign_refusals(self):
        code, out = run(self.root, "2026-12-08T08:00", "drop", DAY, "2", "not this one")
        self.assertEqual(code, 0)
        self.assertEqual(run(self.root, "2026-12-08T08:01", "sign", DAY, "2", "ok fine")[0], 4)
        self.edit("Kind: Feature", "Kind: Feature\nReply-to: https://example.com/not-x")
        self.assertEqual(run(self.root, "2026-12-08T08:02", "sign", DAY, "3", "send 3")[0], 1)

    def test_recheck(self):
        page = b"<html><body><p>Median: 23&nbsp;days</p><script>var x='no';</script></body></html>"

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(page)

            def log_message(self, *a):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = "http://127.0.0.1:%d/" % server.server_port
            s = social.Social(self.root, "2026-12-08T09:00")
            self.edit("Recheck: https://ledgerloop.example/data/payment-days | 23 days", "Recheck: https://ledgerloop.example/x | 23 days")
            fetch = lambda _u: social.read_page(url)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(s.cmd_recheck(social.Date(2026, 12, 8), 1, fetch=fetch), 0)
                self.edit("| 23 days", "| 24 days")
                self.assertEqual(s.cmd_recheck(social.Date(2026, 12, 8), 1, fetch=fetch), 5)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
