import datetime as dt
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_fields as cf  # noqa: E402
import listings  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(HERE))
with open(os.path.join(SKILL, "templates", "platform-limits.json")) as f:
    LIMITS = json.load(f)


class FieldsTest(unittest.TestCase):
    def test_worked_example_fits(self):
        with open(os.path.join(SKILL, "examples", "ledgerloop", "product-hunt-draft.md")) as f:
            errors, warnings = cf.check(cf.parse(f.read()), LIMITS["producthunt"], "Ledgerloop")
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_limits_missing_fields_and_names(self):
        draft = "## name\nLedgerloop\n\n## tagline\n" + "x" * 61 + "\n\n## topics\na\nb\nc\nd\n"
        errors, _ = cf.check(cf.parse(draft), LIMITS["producthunt"])
        text = " | ".join(errors)
        self.assertIn("tagline: 61 characters, the limit is 60", text)
        self.assertIn("description: missing", text)
        self.assertIn("topics: 4 items", text)
        bl = "## name\nLedgerloop\n\n## pitch\nLedgerloop chases late payers\n\n## description\nok\n"
        errors, _ = cf.check(cf.parse(bl), LIMITS["betalist"], "Ledgerloop")
        self.assertIn("pitch: must not repeat the product name", errors)

    def test_live_numbers_in_static_copy_are_flagged(self):
        draft = "## name\nX\n\n## short\nTrusted by 2,000 agencies since 2024\n\n## description\nSave 30% for $39 a month\n"
        _, warnings = cf.check(cf.parse(draft), LIMITS["directory"])
        text = " | ".join(warnings)
        for what in ("a count", "a year", "a percentage", "a price"):
            self.assertIn(what, text)


class ListingsTest(unittest.TestCase):
    def test_register_findings(self):
        tmp = tempfile.mkdtemp()
        facts = os.path.join(tmp, "facts.md")
        with open(facts, "w") as f:
            f.write("## Current\n\n| Fact | Value |\n|---|---|\n| tagline | Invoices that chase late payers |\n\n"
                    "## Retired\n\n| Fact | Old value | Retired on |\n|---|---|---|\n| tagline | Smart invoicing for creatives | 2026-10-01 |\n")
        rows = [
            {"id": "a", "status": "live", "login_owner": "Maya", "last_checked": "2026-12-01", "description": "Invoices that chase late payers"},
            {"id": "b", "status": "pending", "login_owner": "Maya", "listed_on": "2026-11-01", "last_checked": "2026-11-01", "description": "Smart invoicing for creatives"},
            {"id": "c", "status": "live", "login_owner": "", "last_checked": "", "description": "Used by 500 agencies"},
        ]
        found = listings.check(rows, dt.date(2026, 12, 7), 30, listings.retired_values(facts))
        by = {}
        for rid, p in found:
            by.setdefault(rid, []).append(p)
        self.assertNotIn("a", by)
        b = " | ".join(by["b"])
        self.assertIn("still pending", b)
        self.assertIn("more than 30 days ago", b)
        self.assertIn("retired value 'Smart invoicing for creatives'", b)
        c = " | ".join(by["c"])
        self.assertIn("never checked", c)
        self.assertIn("a count", c)
        self.assertIn("no login owner", c)

    def test_worked_example_register_reads(self):
        rows = listings.read(os.path.join(SKILL, "examples", "ledgerloop", "listings.csv"))
        self.assertEqual(len(rows), 4)
        found = listings.check(rows, dt.date(2027, 1, 13), 30)
        self.assertTrue(any("never checked" in p for _, p in found), "planned listings are flagged until checked")


if __name__ == "__main__":
    unittest.main()
