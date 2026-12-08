import datetime as dt
import http.server
import os
import shutil
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import gtm_profile  # noqa: E402
import quick_check as qc  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(HERE))

PAGES = {}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path, _, query = self.path.partition("?")
        route = PAGES.get(path)
        if route is None:
            self.send_response(404)
            self.end_headers()
            return
        status, headers, body = route(query)
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body.encode())


class QuickCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        base = self.base
        PAGES.clear()
        PAGES.update({
            "/": lambda q: (200, {}, '<html><head><meta name="google-site-verification" content="x">'
                            '<script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST123"></script>'
                            "<script>fbq('init', '1');</script></head><body><h1>Ledgerloop</h1>"
                            + "<p>Get paid on time without chasing invoices.</p>" * 10 + "</body></html>"),
            "/robots.txt": lambda q: (200, {}, f"User-agent: *\nAllow: /\n\nUser-agent: OAI-SearchBot\nUser-agent: GPTBot\nDisallow: /\n\nSitemap: {base}/sitemap.xml\n"),
            "/sitemap.xml": lambda q: (200, {}, "<urlset><url><loc>a</loc><lastmod>2026-01-01</lastmod></url><url><loc>b</loc></url></urlset>"),
            "/signup": lambda q: (302, {"Location": "/app/signup"}, ""),
            "/app/signup": lambda q: (200, {}, "<html>signup</html>"),
            "/demo": lambda q: (301, {"Location": "/book?" + q}, ""),
            "/book": lambda q: (200, {}, "<html>book</html>"),
        })

    def test_detects_what_is_in_place(self):
        r = qc.check(self.base)
        self.assertEqual(r["analytics"], ["Google Analytics 4"])
        self.assertEqual(r["analytics_consent"], "loads without a consent banner")
        self.assertEqual(r["ad_pixels"], ["Meta pixel"])
        self.assertEqual(r["verification_tags"], ["Google Search Console"])
        self.assertEqual(r["search_bots_blocked"], ["OAI-SearchBot"])
        self.assertEqual(r["other_bots_blocked"], ["GPTBot"])
        self.assertEqual(r["sitemap"]["urls"], 2)
        self.assertEqual(r["sitemap"]["with_lastmod"], 1)
        self.assertFalse(r["llms_txt"])

    def test_redirect_that_drops_tags_is_caught(self):
        r = qc.check(self.base, signup=self.base + "/signup")
        self.assertFalse(r["tags"]["kept"])
        self.assertEqual(r["tags"]["dropped_at_hop"], 1)
        you, agent = qc.todo(r)
        self.assertTrue(any("Tags are dropped after" in t and "/signup" in t for t in agent))

    def test_redirect_that_keeps_tags_passes(self):
        r = qc.check(self.base, signup=self.base + "/demo")
        self.assertTrue(r["tags"]["kept"])
        self.assertEqual(len(r["tags"]["hops"]), 2)

    def test_gated_analytics(self):
        PAGES["/"] = lambda q: (200, {}, '<script src="https://consent.cookiebot.com/uc.js"></script>'
                                '<script type="text/plain" data-cookieconsent="statistics" '
                                'src="https://www.googletagmanager.com/gtag/js?id=G-X1"></script>' + "<p>text</p>" * 50)
        r = qc.check(self.base)
        self.assertEqual(r["consent_tools"], ["Cookiebot"])
        self.assertEqual(r["analytics_consent"], "waits for consent")

    def test_robots_specific_group_overrides_star(self):
        groups = qc.robots_rules("User-agent: *\nDisallow: /\n\nUser-agent: Googlebot\nAllow: /\n")
        self.assertFalse(qc.blocked_at_root(groups, "Googlebot"))
        self.assertTrue(qc.blocked_at_root(groups, "Bingbot"))

    def test_report_renders(self):
        text = qc.report(qc.check(self.base, signup=self.base + "/signup"))
        self.assertIn("| Analytics | Google Analytics 4 |", text)
        self.assertIn("Search Console", text)


class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "profile.md")
        shutil.copy(os.path.join(SKILL, "examples", "ledgerloop-profile.md"), self.path)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_examples_are_complete(self):
        for name in ("ledgerloop-profile.md", "kestrel-profile.md"):
            p = gtm_profile.load(os.path.join(SKILL, "examples", name))
            self.assertEqual(p.missing(), [], name)
            self.assertTrue(p.channels())

    def test_template_is_all_missing(self):
        p = gtm_profile.load(os.path.join(SKILL, "templates", "profile.md"))
        self.assertIn("Name", p.missing())
        self.assertIn("Fit evidence", p.missing())

    def test_fields_and_channels(self):
        p = gtm_profile.load(self.path)
        self.assertEqual(p.get("name"), "Ledgerloop")
        cold = p.channel("cold-email")
        self.assertTrue(cold["on"])
        self.assertEqual(cold["tracking"], "not run")
        self.assertFalse(p.channel("oss-outreach")["on"])

    def test_update_channel_rewrites_one_row(self):
        gtm_profile.update_channel(self.path, "cold-email", tracking="passed", passed_on="2026-12-08")
        p = gtm_profile.load(self.path)
        self.assertEqual(p.channel("cold-email")["tracking"], "passed")
        self.assertEqual(p.channel("cold-email")["passed_on"], "2026-12-08")
        self.assertEqual(p.channel("linkedin")["tracking"], "not run")
        with self.assertRaises(KeyError):
            gtm_profile.update_channel(self.path, "no-such-channel", tracking="passed")

    def test_holds_expire(self):
        p = gtm_profile.load(self.path)
        holds = p.holds(today=dt.date(2027, 6, 1))
        self.assertTrue(holds)
        self.assertTrue(all(h["expired"] for h in holds))


if __name__ == "__main__":
    unittest.main()
