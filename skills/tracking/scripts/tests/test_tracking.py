import csv
import datetime as dt
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.parse import parse_qs, urlencode, urlparse
from wsgiref.util import setup_testing_defaults

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)
import attribution as attr  # noqa: E402
import check_links  # noqa: E402
import gate  # noqa: E402
import report  # noqa: E402
import utm  # noqa: E402

EXAMPLE_PROFILE = os.path.join(SCRIPTS, "..", "..", "start", "examples", "ledgerloop-profile.md")
ROUTES = {}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path, _, query = self.path.partition("?")
        status, location = ROUTES.get(path, (404, None))
        if callable(location):
            location = location(query)
        self.send_response(status)
        if location:
            self.send_header("Location", location)
        self.end_headers()


class CheckLinksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        tags = urlencode({"utm_source": "linkedin", "utm_medium": "social", "utm_campaign": "202612-launch-v2"})
        ROUTES.update({
            "/pricing": (200, None),
            "/old-pricing": (301, "/pricing"),
            "/keeps": (302, lambda q: "/pricing?" + q),
            "/go/launch": (302, "/pricing?" + tags),
            "/home": (200, None),
        })

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_planted_redirect_that_drops_tags_is_caught(self):
        r = check_links.check(self.base + "/old-pricing?utm_source=linkedin&utm_medium=social&utm_campaign=202612-launch-v2")
        self.assertFalse(r["ok"])
        self.assertTrue(any("loses" in p and "/old-pricing" in p for p in r["problems"]))

    def test_redirect_that_keeps_tags_passes(self):
        r = check_links.check(self.base + "/keeps?utm_source=linkedin&utm_medium=social&utm_campaign=202612-launch-v2")
        self.assertTrue(r["ok"], r["problems"])

    def test_go_link_appends_tags(self):
        expect = {"utm_source": "linkedin", "utm_medium": "social", "utm_campaign": "202612-launch-v2"}
        r = check_links.check(self.base + "/go/launch", expect=expect)
        self.assertTrue(r["ok"], r["problems"])

    def test_tags_after_fragment_are_flagged(self):
        r = check_links.check(self.base + "/home#features?utm_source=x&utm_medium=paid_social&utm_campaign=202612-launch-v2")
        self.assertFalse(r["ok"])
        self.assertTrue(any("after a #" in p for p in r["problems"]))

    def test_register_mode(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "links.csv")
            with open(path, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=utm.FIELDS)
                w.writeheader()
                w.writerow({"id": "l0001", "url": self.base + "/pricing?utm_source=linkedin&utm_medium=social&utm_campaign=202612-launch-v2",
                            "go_link": self.base + "/go/launch", "utm_source": "linkedin", "utm_medium": "social", "utm_campaign": "202612-launch-v2"})
                w.writerow({"id": "l0002", "url": self.base + "/old-pricing?utm_source=x&utm_medium=social&utm_campaign=202612-launch-v2",
                            "utm_source": "x", "utm_medium": "social", "utm_campaign": "202612-launch-v2"})
            items = list(check_links.from_register(path))
            results = [check_links.check(u, e)["ok"] for u, e, _ in items]
            self.assertEqual(results, [True, False])
        finally:
            shutil.rmtree(tmp)


ACCOUNTS, PENDING = [], {}


def sample_app(environ, start_response):
    path = environ["PATH_INFO"]
    q = {k: v[0] for k, v in parse_qs(environ.get("QUERY_STRING", "")).items()}
    first, last = environ["ogtm.first"], environ["ogtm.last"]
    if path == "/auth/google":
        attribution_id = attr.new_attribution_id()
        PENDING[attribution_id] = (first, last)
        state = attr.oauth_state("csrf123", attribution_id)
        start_response("302 Found", [("Location", "/provider/authorize?" + urlencode({"state": state}))])
        return [b""]
    if path == "/provider/authorize":
        start_response("302 Found", [("Location", "/auth/callback?" + urlencode({"code": "abc", "state": q["state"]}))])
        return [b""]
    if path == "/auth/callback":
        csrf, attribution_id = attr.parse_oauth_state(q["state"])
        assert csrf == "csrf123"
        ft, lt = PENDING.pop(attribution_id, (None, None))
        ACCOUNTS.append(attr.signup_fields(ft, lt, "google", consent="accepted"))
        start_response("200 OK", [])
        return [b"welcome"]
    if path == "/signup" and environ["REQUEST_METHOD"] == "POST":
        size = int(environ.get("CONTENT_LENGTH") or 0)
        form = {k: v[0] for k, v in parse_qs(environ["wsgi.input"].read(size).decode()).items()}
        carried = attr.decode(form.get("ogtm", ""))
        ft, lt = (first, last) if first else (carried, carried)
        ACCOUNTS.append(attr.signup_fields(ft, lt, "email", self_reported=form.get("heard"), consent=form.get("consent")))
        start_response("200 OK", [])
        return [b"ok"]
    start_response("200 OK", [("Content-Type", "text/html")])
    return [b"page"]


def call(app, path, query="", cookie="", referer="", method="GET", body=b""):
    environ = {}
    setup_testing_defaults(environ)
    environ.update({"PATH_INFO": path, "QUERY_STRING": query, "REQUEST_METHOD": method, "HTTP_COOKIE": cookie,
                    "wsgi.input": io.BytesIO(body), "CONTENT_LENGTH": str(len(body))})
    if referer:
        environ["HTTP_REFERER"] = referer
    out = {}

    def start_response(status, headers, exc_info=None):
        out["status"], out["headers"] = status, headers

    out["body"] = b"".join(app(environ, start_response))
    return out


class Browser:
    def __init__(self, app):
        self.app, self.jar = app, {}

    def get(self, url, referer="", method="GET", body=b""):
        for _ in range(10):
            p = urlparse(url)
            cookie = "; ".join(f"{k}={v}" for k, v in self.jar.items())
            r = call(self.app, p.path, p.query, cookie, referer, method, body)
            for k, v in r["headers"]:
                if k == "Set-Cookie":
                    name, _, rest = v.partition("=")
                    self.jar[name] = rest.split(";", 1)[0]
            location = dict(r["headers"]).get("Location")
            if r["status"].startswith("302") and location:
                url, referer, method, body = location, "", "GET", b""
                continue
            return r


class AttributionTest(unittest.TestCase):
    def setUp(self):
        ACCOUNTS.clear()
        PENDING.clear()

    def app(self, consent=True):
        return attr.AttributionMiddleware(sample_app, domain="ledgerloop.example", own_hosts={"ledgerloop.example"},
                                          consent=lambda e: consent, secure=False)

    def test_first_touch_wins_last_touch_moves_through_oauth(self):
        b = Browser(self.app())
        b.get("/?utm_source=linkedin&utm_medium=social&utm_campaign=202612-launch-v2&li_fat_id=abc123")
        b.get("/pricing")
        b.get("/pricing", referer="https://ledgerloop.example/")
        b.get("/?utm_source=weekly-ops&utm_medium=paid_newsletter&utm_campaign=202612-sponsor-ops")
        b.get("/auth/google")
        self.assertEqual(len(ACCOUNTS), 1)
        a = ACCOUNTS[0]
        self.assertEqual((a["ft_source"], a["ft_medium"], a["ft_campaign"]), ("linkedin", "social", "202612-launch-v2"))
        self.assertEqual((a["lt_source"], a["lt_medium"]), ("weekly-ops", "paid_newsletter"))
        self.assertEqual(json.loads(a["click_ids"]), {"li_fat_id": "abc123"})
        self.assertEqual(a["signup_method"], "google")

    def test_referrer_only_visit_is_a_touch(self):
        b = Browser(self.app())
        b.get("/", referer="https://news.ycombinator.com/item?id=1")
        b.get("/auth/google")
        self.assertEqual((ACCOUNTS[0]["ft_source"], ACCOUNTS[0]["ft_medium"]), ("hackernews", "social"))
        self.assertEqual(ACCOUNTS[0]["ft_referrer"], "https://news.ycombinator.com")

    def test_declined_consent_stores_nothing_but_form_carries_it(self):
        b = Browser(self.app(consent=False))
        r = b.get("/?utm_source=outbound&utm_medium=email&utm_campaign=202612-cold-agencies&utm_content=step-1")
        self.assertFalse([h for h in r["headers"] if h[0] == "Set-Cookie"])
        self.assertEqual(b.jar, {})
        touch = attr.touch_from_request("/?utm_source=outbound&utm_medium=email&utm_campaign=202612-cold-agencies&utm_content=step-1")
        body = urlencode({"ogtm": attr.encode(touch), "heard": "a cold email from Maya", "consent": "declined"}).encode()
        b.get("/signup", method="POST", body=body)
        a = ACCOUNTS[0]
        self.assertEqual((a["ft_source"], a["ft_content"]), ("outbound", "step-1"))
        self.assertEqual(a["self_reported"], "a cold email from Maya")
        self.assertEqual(a["consent_state_at_signup"], "declined")

    def test_direct_visit_is_not_a_touch(self):
        self.assertIsNone(attr.touch_from_request("/pricing"))
        self.assertIsNone(attr.touch_from_request("/pricing", "https://ledgerloop.example/x", own_hosts={"ledgerloop.example"}))

    def test_values_are_lowercased_and_capped(self):
        t = attr.touch_from_request("/?utm_source=LinkedIn&utm_campaign=" + "x" * 300)
        self.assertEqual(t["s"], "linkedin")
        self.assertEqual(len(t["c"]), attr.MAX_VALUE)

    def test_bad_cookie_is_ignored(self):
        self.assertEqual(attr.read_cookies("ogtm_ft=not-base64!!"), (None, None))


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.profile = os.path.join(self.tmp, "profile.md")
        shutil.copy(EXAMPLE_PROFILE, self.profile)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_gate(self, *args):
        return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "gate.py"), *args, "--profile", self.profile],
                              capture_output=True, text=True)

    def test_blocks_until_passed(self):
        r = self.run_gate("check", "linkedin")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not run", r.stdout)
        self.assertEqual(self.run_gate("pass", "linkedin").returncode, 0)
        r = self.run_gate("check", "linkedin")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_off_channel_and_unknown_channel_are_blocked(self):
        self.assertIn("off in the profile", self.run_gate("check", "oss-outreach").stdout)
        self.assertEqual(self.run_gate("check", "tiktok").returncode, 1)

    def test_stale_pass_is_blocked(self):
        old = (dt.date.today() - dt.timedelta(days=60)).isoformat()
        self.run_gate("pass", "cold-email", "--date", old)
        r = self.run_gate("check", "cold-email")
        self.assertEqual(r.returncode, 1)
        self.assertIn("re-test is due", r.stdout)

    def test_fail_resets(self):
        self.run_gate("pass", "linkedin")
        self.run_gate("fail", "linkedin", "--note", "OAuth drops the source")
        self.assertEqual(self.run_gate("check", "linkedin").returncode, 1)

    def test_paid_ads_channel_blocked_while_off(self):
        r = self.run_gate("check", "linkedin-ads")
        self.assertEqual(r.returncode, 1)


class UtmTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.dir = os.path.join(self.tmp, "gtm")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def cli(self, *args):
        return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "utm.py"), *args, "--dir", self.dir],
                              capture_output=True, text=True)

    def test_build_lint_export(self):
        self.assertEqual(self.cli("init", "--site", "https://ledgerloop.example").returncode, 0)
        r = self.cli("build", "--channel", "linkedin", "--campaign", "202612-launch-v2", "--url",
                     "https://ledgerloop.example/pricing?plan=team", "--content", "post-1", "--slug", "launch")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("https://ledgerloop.example/go/launch", r.stdout)
        self.assertIn("plan=team", r.stdout)
        r = self.cli("build", "--channel", "hackernews", "--campaign", "202612-launch-v2", "--url", "https://ledgerloop.example/")
        self.assertEqual(r.stdout.splitlines()[0], "https://ledgerloop.example/")
        self.assertEqual(self.cli("lint").returncode, 0)
        go = json.loads(self.cli("export-go").stdout)
        self.assertIn("utm_source=linkedin", go["launch"])

    def test_refusals(self):
        self.cli("init", "--site", "https://ledgerloop.example")
        bad = [
            ["--channel", "tiktok", "--campaign", "202612-x", "--url", "https://a.example/"],
            ["--channel", "linkedin", "--campaign", "Launch", "--url", "https://a.example/"],
            ["--channel", "linkedin", "--campaign", "202612-launch", "--url", "https://a.example/", "--content", "Post 1"],
            ["--channel", "x-ads", "--campaign", "202612-launch", "--url", "https://a.example/#fixes"],
            ["--channel", "newsletters", "--campaign", "202612-sponsor", "--url", "https://a.example/"],
            ["--channel", "linkedin", "--campaign", "202612-launch", "--url", "https://a.example/", "--source", "twitter"],
        ]
        for args in bad:
            r = self.cli("build", *args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn("refused", r.stderr)

    def test_slug_conflict_and_lint(self):
        self.cli("init", "--site", "https://ledgerloop.example")
        self.cli("build", "--channel", "linkedin", "--campaign", "202612-a", "--url", "https://ledgerloop.example/a", "--slug", "s")
        r = self.cli("build", "--channel", "linkedin", "--campaign", "202612-b", "--url", "https://ledgerloop.example/b", "--slug", "s")
        self.assertEqual(r.returncode, 2)
        scheme = utm.load_scheme(self.dir)
        rows = [{"id": "x", "channel": "linkedin", "url": "https://a.example/#f?utm_source=LinkedIn", "utm_source": "LinkedIn",
                 "utm_medium": "newsletter", "utm_campaign": "202612-a"}]
        problems = " ".join(utm.lint(scheme, rows))
        self.assertIn("lowercase", problems)
        self.assertIn("medium 'newsletter'", problems)
        self.assertIn("after a #", problems)

    def test_internal_tagged_links(self):
        html = '<a href="/pricing?utm_source=footer">x</a><a href="https://other.example/?utm_source=x">y</a><a href="/about">z</a>'
        self.assertEqual(utm.internal_tagged_links(html, "ledgerloop.example"), ["/pricing?utm_source=footer"])


class ReportTest(unittest.TestCase):
    def test_weekly_table(self):
        rows = [
            {"created_at": "2026-12-08", "ft_source": "linkedin", "ft_medium": "social", "activated_at": "2026-12-09", "paid_at": "", "email": "a@x.example", "self_reported_category": "linkedin"},
            {"created_at": "2026-12-09", "ft_source": "linkedin", "ft_medium": "social", "activated_at": "", "paid_at": "", "email": "b@x.example", "self_reported_category": ""},
            {"created_at": "2026-12-10", "ft_source": "", "ft_medium": "", "activated_at": "2026-12-10", "paid_at": "2026-12-12", "email": "c@x.example", "self_reported_category": "ai-assistant"},
            {"created_at": "2026-12-10", "ft_source": "outbound", "ft_medium": "email", "activated_at": "", "paid_at": "", "email": "test+cold@x.example", "self_reported_category": ""},
            {"created_at": "2026-11-01", "ft_source": "x", "ft_medium": "social", "activated_at": "", "paid_at": "", "email": "d@x.example", "self_reported_category": ""},
        ]
        total, no_source, groups, sr, labels = report.weekly(rows, dt.date(2026, 12, 7))
        self.assertEqual((total, no_source), (3, 1))
        self.assertEqual(groups["linkedin / social"]["Signups"], 2)
        self.assertEqual(groups["linkedin / social"]["Activated"], 1)
        self.assertEqual(groups["(no source)"]["Paid"], 1)
        text = report.render(dt.date(2026, 12, 7), 7, total, no_source, groups, sr, labels)
        self.assertIn("33% with no source", text)
        self.assertIn("More than 30%", text)


if __name__ == "__main__":
    unittest.main()
