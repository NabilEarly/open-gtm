import csv
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import find_evidence as fe  # noqa: E402

SIGNALS = os.path.join(HERE, "..", "..", "templates", "signals.json")
PAGES = {
    "https://acme-data.example/careers": (200, '<script type="application/ld+json">{"datePosted": "2026-11-30"}</script>'
                                          "<h1>Careers</h1><p>Senior engineer. You have helped a team through SOC 2 before.</p>"),
    "https://acme-data.example/security": (200, "<h1>Security</h1><p>We protect customer data for enterprise teams.</p>"),
    "https://acme-data.example/customers": (200, "<p>Trusted by enterprise teams.</p>"),
    "https://quietco.example/security": (200, "<p>Our SOC 2 Type II report is available on request.</p>"),
}


def get(url):
    status, raw = PAGES.get(url, (404, ""))
    return status, raw, url


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.state = os.path.join(self.tmp, "evidence.json")
        with open(SIGNALS) as f:
            self.signals = json.load(f)
        self.profile = {"pitch": self.signals["pitch"], "sender": self.signals["sender_first_name"]}
        self.companies = [{"domain": "acme-data.example", "name": "Acme Data"}, {"domain": "quietco.example", "name": "QuietCo"}]
        self.people = [{"email": "priya@acme-data.example", "first_name": "Priya", "domain": "acme-data.example"},
                       {"email": "sam@quietco.example", "first_name": "Sam", "domain": "quietco.example"}]

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_sourced_draft_for_a_company_with_evidence_and_none_without(self):
        r = fe.run(self.companies, self.signals, self.state, dt.date(2026, 12, 7), self.people, self.profile, get=get)
        self.assertEqual(r["checked"], 2)
        self.assertEqual(r["no_evidence"], ["sam@quietco.example"])
        self.assertEqual(len(r["drafts"]), 1)
        d = r["drafts"][0]
        self.assertEqual(d["Work email"], "priya@acme-data.example")
        self.assertTrue(d["Evidence"].startswith("Evidence: is hiring and the role asks for SOC 2 experience, https://acme-data.example/careers, 2026-11-30"))
        self.assertIn("Hey Priya,", d["Email 1"])
        self.assertIn("Acme Data is hiring and the role asks for SOC 2 experience (as of 2026-11-30).", d["Email 1"])
        self.assertIn("lists no SOC 2 report", d["Email 2 (follow-up)"])
        self.assertTrue(d["Email 1"].rstrip().endswith("Daniel"))
        self.assertEqual(d["problems"], "")
        with open(self.state) as f:
            state = json.load(f)
        self.assertEqual(len(state["acme-data.example"]["findings"]), 2)
        self.assertEqual(state["quietco.example"]["findings"], [])

    def test_companies_are_rechecked_only_after_14_days(self):
        fe.run(self.companies, self.signals, self.state, dt.date(2026, 12, 7), get=get)
        r = fe.run(self.companies, self.signals, self.state, dt.date(2026, 12, 15), get=get)
        self.assertEqual((r["checked"], r["skipped_recent"]), (0, 2))
        r = fe.run(self.companies, self.signals, self.state, dt.date(2026, 12, 22), get=get)
        self.assertEqual(r["checked"], 2)

    def test_weak_signals_alone_never_make_an_email(self):
        only_weak = dict(self.signals, jobs={}, pages=[self.signals["pages"][1]])
        r = fe.run(self.companies[:1], only_weak, self.state, dt.date(2026, 12, 7), self.people[:1], self.profile, get=get)
        self.assertEqual(r["drafts"], [])

    def test_draft_lint(self):
        d = {"Subject": "Hello", "Email 1": "Your plan retires in 12 days, see https://x.example " + "word " * 120, "Email 2 (follow-up)": ""}
        problems = " | ".join(fe.lint_draft(d))
        self.assertIn("relative date", problems)
        self.assertIn("link", problems)
        self.assertIn("words", problems)
        self.assertIn("subject", problems)


if __name__ == "__main__":
    unittest.main()
