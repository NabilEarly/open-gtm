import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import indexnow  # noqa: E402
import revisions_guard  # noqa: E402
import seo_check  # noqa: E402

SITE = "https://ledgerloop.example"
TODAY = dt.date(2026, 12, 7)
DESC = "Ledgerloop sends your invoices, reminds clients before and after the due date, and marks them paid."


def page(title, body, canonical=True, robots="", jsonld=None, h1s=1, path="/"):
    head = f"<title>{title}</title><meta name='description' content='{DESC}'>"
    if canonical:
        head += f"<link rel='canonical' href='{SITE}{path}'>"
    if robots:
        head += f"<meta name='robots' content='{robots}'>"
    for block in jsonld or []:
        head += f"<script type='application/ld+json'>{block}</script>"
    return f"<html><head>{head}</head><body>{'<h1>Heading</h1>' * h1s}{body}</body></html>"


FAQ = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
    {"@type": "Question", "name": "When should the first reminder go out?"},
    {"@type": "Question", "name": "Can I charge a late fee?"}]})

FILES = {
    "index.html": page("Ledgerloop: get paid on time", "<p>Updated November 20, 2026</p>"),
    "pricing/index.html": page("Ledgerloop pricing for agencies, studios and consultancies of every size", "<p>$39</p>", path="/pricing"),
    "guides/late-payments/index.html": page("How to get clients to pay on time", "<h2>When should the first reminder go out?</h2>",
                                            jsonld=[FAQ], h1s=2, path="/guides/late-payments"),
    "guides/reminders/index.html": page("Invoice reminder emails that work", "<p>Updated 2026-11-02</p>", path="/guides/reminders"),
    "guides/templates/index.html": page("Invoice reminder emails that work", "<p>text</p>", jsonld=["{not json"], path="/guides/templates"),
    "about/index.html": page("About Ledgerloop", "<p>We help agencies get paid.</p>", canonical=False),
    "old/index.html": page("An old page", "<p>gone</p>", robots="noindex", path="/old"),
    "compare/paidlater/index.html": page("Ledgerloop vs PaidLater", "<p>fair table</p>", path="/compare/paidlater"),
    "twin/index.html": page("A canonical twin", "<p>twin</p>", canonical=False).replace("<head>", f"<head><link rel='canonical' href='{SITE}/pricing'>"),
    "llms.txt": f"# Ledgerloop\n- [Pricing]({SITE}/pricing)\n- [Docs]({SITE}/docs)\n",
    "sitemap.xml": f"<sitemapindex><sitemap><loc>{SITE}/sitemap-pages.xml</loc></sitemap><sitemap><loc>{SITE}/sitemap-guides.xml</loc></sitemap></sitemapindex>",
    "sitemap-pages.xml": "<urlset>" + "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{lm}</lastmod></url>" for p, lm in [
        ("/", "2026-11-20"), ("/pricing", "2026-11-01"), ("/about", "2027-01-05"), ("/old", "2026-05-01"), ("/missing", "2026-11-01")]) + "</urlset>",
    "sitemap-guides.xml": "<urlset>" + "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{lm}</lastmod></url>" for p, lm in [
        ("/guides/late-payments", "2026-10-01"), ("/guides/reminders", "2026-11-05"), ("/guides/templates", "2026-11-06")]) + "</urlset>",
}
REVISIONS = {"kinds": [{"kind": "static", "prefix": "/", "date": "2026-01-01", "why": "launch", "templates": ["src/pages/*"]},
                       {"kind": "guide", "prefix": "/guides/", "date": "2026-10-24", "why": "new guide layout with FAQ", "templates": ["src/guides/Guide.tsx"]}]}


class SeoCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.dist = os.path.join(cls.tmp, "dist")
        for rel, content in FILES.items():
            path = os.path.join(cls.dist, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(content)
        rev = os.path.join(cls.tmp, "page-revisions.json")
        with open(rev, "w") as f:
            json.dump(REVISIONS, f)
        cls.report = seo_check.check_dist(cls.dist, SITE, seo_check.load_revisions(rev), TODAY)
        cls.text, cls.errors = seo_check.summarize(cls.report)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def issues(self, path):
        return " | ".join(m for p in self.report["pages"] if p["url"] == SITE + path for _, m in p["issues"])

    def test_every_planted_mistake_is_caught(self):
        self.assertIn("title is 72 characters (max 60)", self.issues("/pricing"))
        late = self.issues("/guides/late-payments")
        self.assertIn("2 h1 elements", late)
        self.assertIn("FAQ structured data asks questions the page does not show", late)
        self.assertIn("before the 'guide' revision of 2026-10-24", late)
        self.assertIn("page says updated 2026-11-02 but lastmod is 2026-11-05", self.issues("/guides/reminders"))
        self.assertIn("do not parse", self.issues("/guides/templates"))
        about = self.issues("/about")
        self.assertIn("without a canonical", about)
        self.assertIn("in the future", about)
        self.assertIn("noindex page is listed in the sitemap", self.issues("/old"))
        site = " | ".join(m for _, m in self.report["site"])
        self.assertIn("/missing, which is not a page", site)
        self.assertIn("/compare/paidlater is indexable but not in any sitemap", site)
        self.assertIn("llms.txt links to https://ledgerloop.example/docs", site)
        self.assertIn("title used on 2 pages", site)

    def test_clean_page_and_canonical_twin_raise_nothing(self):
        self.assertEqual(self.issues("/"), "")
        self.assertNotIn("/twin", " | ".join(m for _, m in self.report["site"]))

    def test_build_date_lastmod_is_flagged(self):
        entries = [(f"{SITE}/p{i}", "2026-12-07") for i in range(25)]
        issues = seo_check.site_wide([], entries)
        self.assertTrue(any("following the build" in m for _, m in issues))
        mixed = [(f"{SITE}/p{i}", f"2026-11-{i % 28 + 1:02d}") for i in range(25)]
        self.assertFalse(seo_check.site_wide([], mixed))

    def test_dates_in_several_formats(self):
        self.assertEqual(seo_check.to_date("December 7, 2026"), dt.date(2026, 12, 7))
        self.assertEqual(seo_check.to_date("7 December 2026"), dt.date(2026, 12, 7))
        self.assertEqual(seo_check.to_date("2026-12-07T10:00:00Z"), dt.date(2026, 12, 7))
        self.assertIsNone(seo_check.to_date("soon"))


class IndexNowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.state = os.path.join(self.tmp, "state.json")
        self.pages = {f"{SITE}/a": "2026-11-01", f"{SITE}/b": "2026-11-02", f"{SITE}/c": "2026-11-03"}
        self.posts = []

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def get(self, url):
        if url == f"{SITE}/k3y.txt":
            return 200, "k3y\n"
        if url == f"{SITE}/sitemap.xml":
            return 200, "<urlset>" + "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in self.pages.items()) + "</urlset>"
        return 404, ""

    def post(self, url, body, code=202):
        self.posts.append(body)
        return code

    def test_sends_only_what_changed_and_gone_urls_once(self):
        r = indexnow.run(SITE, "k3y", None, self.state, get=self.get, post=self.post)
        self.assertEqual((r["new"], r["sent"]), (3, 3))
        self.assertEqual(self.posts[0]["host"], "ledgerloop.example")
        self.assertEqual(self.posts[0]["keyLocation"], f"{SITE}/k3y.txt")
        r = indexnow.run(SITE, "k3y", None, self.state, get=self.get, post=self.post)
        self.assertEqual(r["sent"], 0)
        self.pages[f"{SITE}/b"] = "2026-12-01"
        del self.pages[f"{SITE}/c"]
        r = indexnow.run(SITE, "k3y", None, self.state, get=self.get, post=self.post)
        self.assertEqual((r["changed"], r["gone"], r["sent"]), (1, 1, 2))
        r = indexnow.run(SITE, "k3y", None, self.state, get=self.get, post=self.post)
        self.assertEqual(r["sent"], 0)

    def test_429_records_nothing(self):
        r = indexnow.run(SITE, "k3y", None, self.state, get=self.get, post=lambda u, b: 429)
        self.assertIn("stopped", r)
        self.assertFalse(os.path.exists(self.state))

    def test_missing_key_file_sends_nothing(self):
        with self.assertRaises(SystemExit):
            indexnow.run(SITE, "other", None, self.state, get=self.get, post=self.post)
        self.assertEqual(self.posts, [])


class RevisionsGuardTest(unittest.TestCase):
    def test_template_change_without_revision_bump(self):
        kinds = REVISIONS["kinds"]
        before = {"static": "2026-01-01", "guide": "2026-10-24"}
        found = revisions_guard.findings(kinds, ["src/guides/Guide.tsx", "README.md"], before, TODAY)
        self.assertEqual(len(found), 1)
        self.assertIn("'guide' revision is still 2026-10-24", found[0])
        bumped = [dict(kinds[1], date="2026-12-07")]
        self.assertEqual(revisions_guard.findings(bumped, ["src/guides/Guide.tsx"], before, TODAY), [])
        future = [dict(kinds[0], date="2027-01-01")]
        self.assertIn("in the future", revisions_guard.findings(future, [], {}, TODAY)[0])


if __name__ == "__main__":
    unittest.main()
