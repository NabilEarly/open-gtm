import json
import os
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import contact_sheet  # noqa: E402
import payback  # noqa: E402
import render_ads  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(HERE))
with open(os.path.join(SKILL, "templates", "benchmarks.json")) as f:
    BENCH = json.load(f)


class PaybackTest(unittest.TestCase):
    def test_self_serve_example(self):
        r = payback.compute(price=39, margin=0.8, churn=0.04, payback_months=12, signup_to_paid=0.08, click_to_signup=0.04)
        self.assertEqual(r["gross_profit_per_month"], 31.2)
        self.assertEqual(r["max_cac"], 260.0)
        self.assertEqual(r["max_cac_limited_by"], "a third of lifetime value")
        self.assertEqual(r["allowed_cost_per_signup"], 20.8)
        self.assertEqual(r["allowed_cpc"], 0.83)
        verdicts = {name: v for name, _, _, _, v, _ in payback.compare(r, BENCH)}
        self.assertTrue(all(v == "will not pay back at median costs" for v in verdicts.values()))

    def test_sales_led_example_picks_channels_that_fit_the_deal(self):
        r = payback.compute(deal=18000, margin=0.5, one_off=True, lead_to_customer=0.10, click_to_lead=0.03)
        self.assertEqual((r["max_cac"], r["allowed_cost_per_lead"], r["allowed_cpc"]), (3000.0, 300.0, 9.0))
        verdicts = {name: v for name, _, _, _, v, _ in payback.compare(r, BENCH)}
        self.assertEqual(verdicts["google-search"], "can work")
        self.assertEqual(verdicts["linkedin"], "only with better than median conversion")
        self.assertEqual(verdicts["reddit"], "will not pay back at median costs")

    def test_payback_months_can_be_the_limit(self):
        r = payback.compute(price=100, margin=0.8, churn=0.01, payback_months=6)
        self.assertEqual(r["max_cac"], 480.0)
        self.assertEqual(r["max_cac_limited_by"], "payback months")


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_every_size_and_clean_versions_only_with_a_screenshot(self):
        spec = os.path.join(self.tmp, "ads.json")
        with open(os.path.join(SKILL, "templates", "ads.json")) as f:
            data = json.load(f)
        with open(os.path.join(self.tmp, "shot.png"), "wb") as f:
            f.write(b"")
        data["ads"][0]["proof"] = {"screenshot": "shot.png"}
        data["platforms"] = ["meta", "google"]
        with open(spec, "w") as f:
            json.dump(data, f)
        names = render_ads.run(spec, os.path.join(self.tmp, "out"), html_only=True, date="20261207")
        self.assertEqual(len(names), 3 * 3 + 3 * 3 + 3)
        self.assertIn("20261207_meta_c1-problem_1080x1920", names)
        self.assertIn("20261207_google_c1-problem_1200x628_clean", names)
        self.assertNotIn("20261207_google_c2-question_1200x628_clean", names)
        with open(os.path.join(self.tmp, "out", "20261207_google_c1-problem_1200x628_clean.html")) as f:
            clean = f.read()
        self.assertNotIn("<h1>", clean)
        self.assertNotIn("Kestrel Assurance", clean.split("<body>")[1])
        with open(os.path.join(self.tmp, "out", "20261207_meta_c2-question_1080x1920.html")) as f:
            story = f.read()
        self.assertIn("top: 269px", story)
        self.assertIn("bottom: 672px", story)
        self.assertIn("stuck on question one?", story)

    def test_text_is_escaped(self):
        doc = render_ads.build({"id": "x", "headline": ["Tom & Jerry <b>"]}, {"name": "A"}, None, 1200, 1200, self.tmp)
        self.assertIn("Tom &amp; Jerry &lt;b&gt;", doc)

    @unittest.skipUnless(render_ads.find_chrome(), "Chrome not installed")
    def test_renders_png_at_the_exact_size(self):
        out = os.path.join(self.tmp, "png")
        render_ads.run(os.path.join(SKILL, "templates", "ads.json"), out, platforms=["x"], date="20261207")
        png = os.path.join(out, "20261207_x_c1-problem_1200x628.png")
        with open(png, "rb") as f:
            head = f.read(24)
        self.assertEqual(struct.unpack(">II", head[16:24]), (1200, 628))
        doc, w, h = contact_sheet.build(out, sorted(os.listdir(out)))
        self.assertIn("20261207_x_c1-problem_1200x628.png", doc)


if __name__ == "__main__":
    unittest.main()
