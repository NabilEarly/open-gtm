import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import recipe_check as rc  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
PROFILE = os.path.join(REPO, "skills", "start", "examples", "ledgerloop-profile.md")
EXTRA = {
    "X_PROFILE_URL": "https://x.com/ledgerloop", "X_HANDLE": "@ledgerloop",
    "LINKEDIN_ADMIN_URL": "https://www.linkedin.com/company/0/admin/", "LINKEDIN_PAGE_NAME": "Ledgerloop",
    "GITHUB_LOGIN": "ledgerloop-bot", "SEARCH_BUDGET": "20", "SHEET_URL": "https://docs.google.com/spreadsheets/d/x",
    "CONTACTS_PER_RUN": "40", "CREDIT_BUDGET": "60", "SITE_REPO": "site", "SHIP_MODE": "review",
    "SEARCH_CONSOLE_PROPERTY": "sc-domain:ledgerloop.example", "ACCOUNTS_EXPORT": "a read-only query",
    "SIGNUP_URL": "https://ledgerloop.example/signup", "LAUNCH_NAME": "Ledgerloop 2", "LAUNCH_DATE": "2027-01-12",
    "LAUNCH_PAGES": "the launch page", "WATCH_HOURS": "7-21", "LAUNCH_DAY": "12", "LAUNCH_MONTH": "1",
}


class RecipeTest(unittest.TestCase):
    def test_every_recipe_passes(self):
        paths = rc.recipe_paths()
        self.assertGreaterEqual(len(paths), 12)
        for path in paths:
            self.assertEqual(rc.check_recipe(path), [], os.path.basename(path))

    def test_cron_problems(self):
        self.assertEqual(rc.cron_problems("0 9 * * 1-5"), [])
        self.assertEqual(rc.cron_problems("*/15 8-18 1,15 * *"), [])
        self.assertTrue(rc.cron_problems("0 9 * * MON"))
        self.assertTrue(rc.cron_problems("0 24 * * *"))
        self.assertTrue(rc.cron_problems("0 9 * * 7"))
        self.assertTrue(rc.cron_problems("0 9 * *"))

    def test_every_recipe_fills_with_nothing_left(self):
        tmp = tempfile.mkdtemp()
        try:
            gtm = os.path.join(tmp, "gtm")
            os.makedirs(gtm)
            profile = os.path.join(gtm, "profile.md")
            with open(PROFILE) as f:
                text = f.read()
            text = re.sub(r"(?m)^(\| [a-z-]+ \|) off \|", r"\1 on |", text)
            with open(profile, "w") as f:
                f.write(text)
            sets = ["%s=%s" % kv for kv in EXTRA.items()]
            for path in rc.recipe_paths():
                name = os.path.basename(path)[:-3]
                out = os.path.join(tmp, "tasks", name + ".md")
                with contextlib.redirect_stderr(io.StringIO()):
                    rc.fill(name, profile, tmp, sets, out, False)
                with open(out) as f:
                    filled = f.read()
                self.assertNotIn("{{", filled, name)
                self.assertTrue(filled.startswith("---\nname: %s\ndescription: " % name), name)
                self.assertIn("Ledgerloop", filled)
                self.assertIn("## Rules for every run", filled)
                self.assertIn(os.path.abspath(tmp), filled)
        finally:
            shutil.rmtree(tmp)

    def test_fill_refuses_missing_values_and_off_channels(self):
        tmp = tempfile.mkdtemp()
        try:
            profile = os.path.join(tmp, "profile.md")
            with open(PROFILE) as f:
                text = f.read()
            with open(profile, "w") as f:
                f.write(re.sub(r"(?m)^\| x \| on \|", "| x | off |", text))
            with self.assertRaises(SystemExit) as err:
                rc.fill("oss-queue-daily", profile, tmp, [], None, False)
            self.assertIn("GITHUB_LOGIN", str(err.exception))
            sets = ["%s=%s" % kv for kv in EXTRA.items()]
            with self.assertRaises(SystemExit) as err:
                rc.fill("social-publish", profile, tmp, sets, None, False)
            self.assertIn("off", str(err.exception))
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
