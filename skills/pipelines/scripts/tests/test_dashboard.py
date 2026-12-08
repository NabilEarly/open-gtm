import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import dashboard_data as dd  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
SKILL = os.path.dirname(os.path.dirname(HERE))
TODAY = dt.date(2026, 12, 8)


def row(engine, key, named=False, cited=False, rec=None, error=None):
    rec = rec if rec is not None else []
    return {"week": "", "engine": engine, "key": key, "question": "question " + key, "own_named": named, "own_cited": cited,
            "own_retrieved": cited, "recommended": rec, "own_position": rec.index("Ledgerloop") + 1 if "Ledgerloop" in rec else None,
            "cost_usd": 0.01, "error": error}


class DashboardData(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.gtm = os.path.join(self.tmp, "gtm")
        os.makedirs(self.gtm)
        shutil.copy(os.path.join(REPO, "skills", "start", "examples", "ledgerloop-profile.md"), os.path.join(self.gtm, "profile.md"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, rel, text):
        path = os.path.join(self.gtm, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_empty_workspace_says_what_is_missing(self):
        data = dd.build(self.gtm, today=TODAY)
        self.assertEqual(data["company"]["name"], "Ledgerloop")
        for key in ("ai", "apps", "brave", "search", "signups", "runs"):
            self.assertFalse(data[key]["available"], key)
            self.assertTrue(data[key]["why"])

    def test_panel_weeks_questions_and_share_of_voice(self):
        self.write("aeo/brand.json", json.dumps({"brand": "Ledgerloop"}))
        first = [row("openai", "q01", named=True, rec=["Billstack"]), row("openai", "q02")]
        second = [row("openai", "q01", named=True, cited=True, rec=["Ledgerloop", "Billstack"]),
                  row("openai", "q02", error="timeout"), row("openai", "q02", rec=["PaidLater"]),
                  row("anthropic", "q01", rec=[]), row("anthropic", "q02", named=True, rec=["Billstack", "Ledgerloop"])]
        self.write("aeo/panel/2026-11-30.jsonl", "\n".join(json.dumps(r) for r in first))
        self.write("aeo/panel/2026-12-07.jsonl", "\n".join(json.dumps(r) for r in second))
        ai = dd.build(self.gtm, today=TODAY)["ai"]
        self.assertTrue(ai["available"])
        self.assertEqual([w["week"] for w in ai["weeks"]], ["2026-11-30", "2026-12-07"])
        latest = ai["weeks"][-1]
        self.assertEqual(latest["total"]["answers"], 4)
        self.assertEqual(latest["total"]["recommended"], 2)
        self.assertEqual(latest["engines"]["openai"]["cited"], 1)
        self.assertEqual(ai["open_ground"], 1)
        self.assertEqual(ai["engine_names"], {"anthropic": "Claude", "openai": "ChatGPT"})
        q1 = next(q for q in ai["questions"] if q["key"] == "q01")
        self.assertEqual((q1["recommended_by"], q1["judged_by"]), (1, 2))
        self.assertEqual(ai["instead"][0], {"name": "PaidLater", "count": 1})
        voices = {v["name"]: v["count"] for v in ai["share_of_voice"]}
        self.assertEqual(voices, {"Billstack": 2, "Ledgerloop": 2, "PaidLater": 1})

    def test_search_brave_apps_and_runs(self):
        self.write("seo/search-console/2026-12-08.md", "# Search Console\n\n| Metric | Last week | This week | Change | Read from |\n"
                   "|---|---|---|---|---|\n| Indexed | 281 | 290 | +9 | x |\n| Clicks (7 days) | 81 | 85 | +4 | x |\n"
                   "| Average position (7 days) | 25.0 | 24.7 | -0.3 | x |\n")
        self.write("seo/search-console/notes.md", "no table here")
        self.write("aeo/brave-ranks.csv", "date,id,question,rank,first_result\n2026-11-02,q01,a,9,\n2026-12-07,q01,a,6,\n2026-12-07,q02,b,,\n")
        self.write("aeo/runs/2026-12-monthly/results.json", json.dumps({"scored": "2026-12-07", "summary": {"groups": {
            "engine:chatgpt": {"recommended": {"yes": 4, "of": 10}}, "all": {"recommended": {"yes": 9, "of": 30}}}}}))
        self.write("private/runs/social-publish/2026-12-07-1004.md", "- Status: running\n\n- Status: stopped (wrong account)\n")
        self.write("private/runs/social-publish/2026-12-06-1003.md", "- Status: done\n")
        data = dd.build(self.gtm, today=TODAY)
        self.assertEqual(data["search"]["latest"]["indexed"], {"now": 290, "before": 281})
        self.assertEqual(data["search"]["latest"]["position"]["now"], 24.7)
        self.assertEqual(data["brave"]["questions"][0], {"id": "q01", "question": "a", "rank": 6, "previous": 9})
        self.assertIsNone(data["brave"]["questions"][1]["rank"])
        self.assertEqual(data["apps"]["runs"][0]["engines"], {"chatgpt": {"recommended": 4, "of": 10}})
        task = data["runs"]["tasks"][0]
        self.assertEqual((task["task"], task["status"], task["runs"], task["last"]), ("social-publish", "stopped", 2, "2026-12-07 10:04"))
        self.assertEqual(sum(d["count"] for d in data["runs"]["days"]), 2)

    def test_signups_by_week_leave_rows_behind(self):
        self.write("private/scoreboard/accounts-2026-12-07.csv",
                   "created_at,ft_source,activated_at,email,is_test\n"
                   "2026-12-01,google,2026-12-02,maya@client.example,\n"
                   "2026-12-02,,,ana@client.example,\n"
                   "2026-12-03,google,,test+1@ledgerloop.example,\n"
                   "2026-12-04,chatgpt.com,,lee@client.example,true\n"
                   "2026-11-24,linkedin,,kim@client.example,\n")
        data = dd.build(self.gtm, today=TODAY)
        weeks = {w["week"]: w for w in data["signups"]["weeks"]}
        self.assertEqual(len(weeks), 12)
        self.assertEqual(weeks["2026-11-30"]["signups"], 2)
        self.assertEqual(weeks["2026-11-30"]["activated"], 1)
        self.assertEqual(weeks["2026-11-30"]["by_source"]["(no source)"], 1)
        self.assertEqual(weeks["2026-11-23"]["by_source"]["linkedin"], 1)
        self.assertNotIn("@", json.dumps(data))

    def test_gates_and_holds_from_the_profile(self):
        data = dd.build(self.gtm, today=TODAY)
        self.assertTrue(all(not g["open"] for g in data["gates"]))
        self.assertIn("cold-email", [g["channel"] for g in data["gates"]])
        self.assertNotIn("x", [g["channel"] for g in data["gates"]])
        self.assertTrue(data["holds"])

    def test_the_shipped_sample_matches_the_dashboard_types(self):
        with open(os.path.join(SKILL, "dashboard", "data", "data.json"), encoding="utf-8") as f:
            sample = json.load(f)
        self.assertTrue(sample["sample"])
        self.assertEqual(sample["version"], 1)
        for key in ("ai", "apps", "brave", "search", "signups", "runs"):
            self.assertTrue(sample[key]["available"], key)
        self.assertNotIn("@", json.dumps(sample))


if __name__ == "__main__":
    unittest.main()
