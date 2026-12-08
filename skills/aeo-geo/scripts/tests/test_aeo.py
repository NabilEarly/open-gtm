import datetime as dt
import http.server
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import brave_rank  # noqa: E402
import facts_drift  # noqa: E402
import merge_recommended  # noqa: E402
import panel  # noqa: E402
import score_answers as sa  # noqa: E402
import site_check  # noqa: E402

FIXTURE = os.path.join(HERE, "fixture", "aeo")


class AeoTemp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.aeo = os.path.join(self.tmp, "aeo")
        shutil.copytree(FIXTURE, self.aeo)
        self.run_dir = os.path.join(self.aeo, "runs", "2026-12-07-audit")

    def tearDown(self):
        shutil.rmtree(self.tmp)


class ScoreTest(AeoTemp):
    def test_names_in_order_aliases_and_citations(self):
        answers, _ = sa.score(self.run_dir, self.aeo)
        q1 = answers["chatgpt/q01"]
        self.assertEqual(q1["named"], ["Invoicely Pro", "Ledgerloop", "Billstack"])
        self.assertTrue(q1["own_named"])
        self.assertTrue(q1["own_cited"])
        self.assertIn("Invoicely Pro", q1["cited_brands"])
        self.assertIn("reviews.example", q1["domains"])

    def test_look_alike_company_and_bare_urls_are_not_mentions(self):
        answers, _ = sa.score(self.run_dir, self.aeo)
        q3 = answers["chatgpt/q03"]
        self.assertNotIn("Ledgerloop", q3["named"])
        self.assertEqual(q3["named"], ["PaidLater", "Billstack", "Invoicely Pro"])
        self.assertEqual(q3["domains"], ["billstack.example"])

    def test_branded_questions_stay_out_of_the_score(self):
        _, summary = sa.score(self.run_dir, self.aeo)
        self.assertEqual(summary["groups"]["all"]["answers"], 4)
        self.assertEqual(summary["groups"]["engine:chatgpt"]["named"], {"yes": 1, "of": 3})
        self.assertEqual(summary["unfilled"], 4)

    def test_merge_then_score_gives_recommendations_labels_and_voice(self):
        sa.score(self.run_dir, self.aeo)
        filled = {
            "chatgpt/q01": ["Invoicely", "ledgerloop.example"],
            "chatgpt/q02": ["PaidLater"],
            "chatgpt/q03": ["Billstack", "Invoicely Pro", "Tallybooks"],
            "claude/q01": [],
        }
        unknown, untracked = merge_recommended.merge(self.run_dir, filled, self.aeo)
        self.assertEqual(unknown, [])
        self.assertEqual(dict(untracked), {"Tallybooks": 1})
        answers, summary = sa.score(self.run_dir, self.aeo)
        self.assertEqual(answers["chatgpt/q01"]["recommended"], ["Invoicely Pro", "Ledgerloop"])
        self.assertEqual(answers["chatgpt/q01"]["position"], 2)
        self.assertEqual(summary["groups"]["all"]["recommended"], {"yes": 1, "of": 4})
        self.assertEqual(answers["claude/q01"]["label"], "open-ground")
        self.assertEqual(answers["chatgpt/q02"]["label"], "not-in-running")
        self.assertEqual(summary["open_ground"], ["claude/q01"])
        self.assertEqual(summary["share_of_voice"]["Invoicely Pro"], round(2 / 6, 3))
        self.assertEqual(summary["groups"]["words:buyer"]["recommended"], {"yes": 0, "of": 2})
        text = sa.render(summary, "Ledgerloop")
        self.assertIn("| all | 4 |", text)

    def test_hand_label_survives_rescoring(self):
        sa.score(self.run_dir, self.aeo)
        merge_recommended.merge(self.run_dir, {"chatgpt/q02": {"recommended": ["PaidLater"], "label": "wrong-facts"}}, self.aeo)
        answers, _ = sa.score(self.run_dir, self.aeo)
        self.assertEqual(answers["chatgpt/q02"]["label"], "wrong-facts")
        with self.assertRaises(SystemExit):
            merge_recommended.merge(self.run_dir, {"chatgpt/q02": {"recommended": [], "label": "bad-label"}}, self.aeo)

    def test_samples_show_flips(self):
        text = sa.samples([self.run_dir, os.path.join(self.aeo, "runs", "2026-12-07-audit-s2")], self.aeo)
        self.assertIn("| chatgpt/q01 | 1 of 2 | - | flips between samples |", text)

    def test_new_run_folders_never_collide(self):
        path = sa.new_run(self.aeo, "monthly", today=dt.date(2027, 1, 4))
        self.assertTrue(path.endswith("2027-01-monthly"))
        self.assertTrue(sa.new_run(self.aeo, "quarterly", today=dt.date(2027, 1, 4)).endswith("2027-q1-quarterly"))
        self.assertTrue(sa.new_run(self.aeo, "audit", today=dt.date(2027, 1, 4), sample=2).endswith("2027-01-04-audit-s2"))
        with self.assertRaises(SystemExit):
            sa.new_run(self.aeo, "monthly", today=dt.date(2027, 1, 20))

    def test_compare_refuses_different_question_sets(self):
        sa.score(self.run_dir, self.aeo)
        other = os.path.join(self.aeo, "runs", "2026-12-07-audit-s2")
        sa.score(other, self.aeo)
        with self.assertRaises(SystemExit) as e:
            sa.compare(self.run_dir, other)
        self.assertIn("engines differ", str(e.exception))
        with open(os.path.join(self.aeo, "questions.md"), "a") as f:
            f.write("| q04 | invoicing with stripe | best | category |\n")
        sa.score(other, self.aeo)
        with self.assertRaises(SystemExit) as e:
            sa.compare(self.run_dir, other)
        self.assertIn("question sets differ", str(e.exception))


SITE = {}


class SiteHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        if "PerplexityBot" in self.headers.get("User-Agent", "") and path == "/":
            self.send_response(403)
            self.end_headers()
            return
        status, headers, body = SITE.get(path, (404, {}, ""))
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body.encode())


class SiteCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SiteHandler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        b = cls.base
        urls = "".join(f"<url><loc>{b}/guides/g{i}</loc><lastmod>2026-12-07</lastmod></url>" for i in range(24))
        page = lambda title, extra="": (200, {}, f"<html><head><title>{title}</title><link rel='canonical' href='{b}/{title}'>{extra}</head><body>" + "<p>Real words about invoices.</p>" * 20 + "</body></html>")
        SITE.update({
            "/": (200, {}, "<html><head><script>app()</script></head><body><div id=root></div></body></html>"),
            "/robots.txt": (200, {}, f"User-agent: *\nAllow: /\n\nUser-agent: OAI-SearchBot\nDisallow: /pricing\n\nUser-agent: GPTBot\nDisallow: /\n\nSitemap: {b}/sitemap.xml\n"),
            "/pricing": (200, {}, "<html><body><p>Contact us for pricing.</p></body></html>"),
            "/sitemap.xml": (200, {}, f"<urlset><url><loc>{b}/pricing</loc></url><url><loc>{b}/compare/paidlater</loc></url><url><loc>{b}/terms</loc></url>{urls}</urlset>"),
            "/compare/paidlater": page("compare/paidlater", "<meta name='robots' content='noindex'>"),
            "/terms": page("legal"),
        })
        for i in range(24):
            SITE[f"/guides/g{i}"] = page(f"guides/g{i}")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_finds_the_planted_problems(self):
        r = site_check.run(self.base, crawl=3)
        text = "\n".join(r["problems"])
        self.assertIn("OAI-SearchBot", text)
        self.assertEqual(r["blocked"]["OAI-SearchBot"]["paths"], ["/pricing"])
        self.assertEqual(r["blocked"]["GPTBot"]["role"], "training")
        self.assertEqual(r["cdn_differs_for"], {"PerplexityBot": 403})
        self.assertIn("characters of text before JavaScript", text)
        self.assertIn("no prices in its text", text)
        self.assertIn("same day", text)
        self.assertTrue(any("compare/paidlater" in p and "noindex" in p for p in r["problems"]))
        self.assertTrue(any("/terms" in p and "canonical points to" in p for p in r["problems"]) or r["pages"][-1]["url"].endswith("g0"))

    def test_robots_longest_match_and_wildcards(self):
        g = site_check.robots_groups("User-agent: *\nDisallow: /docs/\nAllow: /docs/public/\nDisallow: /*.pdf$\n")
        self.assertFalse(site_check.allowed(g, "Bingbot", "/docs/private"))
        self.assertTrue(site_check.allowed(g, "Bingbot", "/docs/public/a"))
        self.assertFalse(site_check.allowed(g, "Bingbot", "/files/a.pdf"))
        self.assertTrue(site_check.allowed(g, "Bingbot", "/files/a.pdf?x=1"))

    def test_crawl_order_puts_buying_pages_first_and_legal_last(self):
        order = site_check.crawl_order(["https://a.example/terms", "https://a.example/blog/x", "https://a.example/pricing",
                                        "https://a.example/about", "https://a.example/compare/y"])
        self.assertEqual(order[-1], "https://a.example/terms")
        self.assertLess(order.index("https://a.example/pricing"), order.index("https://a.example/about"))


def fake_post(responses, calls):
    def post(url, headers, body):
        calls.append((url, body))
        key = "judge" if ("output_config" in body and "format" in body.get("output_config", {})) or "text" in body else url
        return responses[key] if not callable(responses[key]) else responses[key](body)
    return post


OPENAI_BODY = {"output": [
    {"type": "web_search_call", "action": {"sources": [{"url": "https://reviews.example/best"}, {"url": "https://ledgerloop.example/pricing"}]}},
    {"type": "message", "content": [{"type": "output_text", "text": "Invoicely Pro is the usual pick; Ledgerloop if you want reminders.",
                                       "annotations": [{"type": "url_citation", "url": "https://reviews.example/best"}]}]}],
    "usage": {"input_tokens": 1000, "output_tokens": 500}}
ANTHROPIC_BODY = {"stop_reason": "end_turn", "content": [
    {"type": "server_tool_use", "name": "web_search"},
    {"type": "web_search_tool_result", "content": [{"type": "web_search_result", "url": "https://ledgerloop.example/"}]},
    {"type": "text", "text": "Ledgerloop chases late payers.", "citations": [{"type": "web_search_result_location", "url": "https://ledgerloop.example/"}]}],
    "usage": {"input_tokens": 2000, "output_tokens": 300, "server_tool_use": {"web_search_requests": 1}}}
PERPLEXITY_BODY = {"output": [
    {"type": "search_results", "results": [{"url": "https://paidlater.example/"}, {"url": "https://billstack.example/"}]},
    {"type": "message", "content": [{"type": "output_text", "text": "PaidLater [1] is popular."}]}],
    "usage": {"input_tokens": 100, "output_tokens": 50}}
GEMINI_BODY = {"steps": [{"type": "google_search_call"}, {"type": "model_output", "content": [{"type": "text", "text": "Try Billstack.",
    "annotations": [{"type": "url_citation", "url": "https://vertexaisearch.cloud.google.com/grounding-api-redirect/x", "title": "billstack.example"}]}]}],
    "usage": {"input_tokens": 80, "output_tokens": 20}}
PRICE = {"input_per_mtok": 1.0, "output_per_mtok": 2.0, "per_search": 0.01}


class PanelTest(AeoTemp):
    def config(self, **over):
        c = {"caps": {"max_calls": 50, "max_usd": 5, "max_minutes": 5},
             "engines": {e: {"model": "m", "price": dict(PRICE)} for e in ("openai", "anthropic", "perplexity", "gemini")},
             "judge": {"engine": "anthropic", "model": "judge-model"},
             "questions": [{"key": "best", "text": "best invoicing for agencies"}, {"key": "late", "text": "stop late payers"}]}
        c.update(over)
        return c

    def env(self, *engines):
        names = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "perplexity": "PERPLEXITY_API_KEY", "gemini": "GEMINI_API_KEY"}
        return {names[e]: "test-key" for e in engines}

    def test_parsers_read_structured_fields_only(self):
        a = panel.parse_openai(OPENAI_BODY)
        self.assertEqual(a["cited"], ["https://reviews.example/best"])
        self.assertEqual(len(a["urls"]), 3)
        self.assertEqual(a["searches"], 1)
        c = panel.parse_anthropic(ANTHROPIC_BODY)
        self.assertEqual(c["cited"], ["https://ledgerloop.example/"])
        self.assertEqual(c["searches"], 1)
        p = panel.parse_perplexity(PERPLEXITY_BODY)
        self.assertEqual(p["cited"], ["https://paidlater.example/"])
        self.assertEqual(panel.parse_perplexity({"output": [{"type": "search_results", "results": [{"url": "https://a.example"}]},
                                                            {"type": "message", "content": [{"text": "x [web:1]"}]}]})["cited"], ["https://a.example"])
        g = panel.parse_gemini(GEMINI_BODY)
        self.assertEqual(g["urls"], [])
        self.assertEqual(g["domains"], ["billstack.example"])
        with self.assertRaises(ValueError):
            panel.parse_anthropic({"stop_reason": "refusal", "content": []})

    def test_refuses_without_caps_or_prices(self):
        with self.assertRaises(SystemExit) as e:
            panel.run(self.config(caps={"max_calls": 10}), self.aeo, self.env("openai"), post=lambda *a: (200, {}))
        self.assertIn("caps.max_usd", str(e.exception))
        c = self.config()
        c["engines"]["openai"]["price"]["input_per_mtok"] = None
        with self.assertRaises(SystemExit) as e:
            panel.run(c, self.aeo, self.env("openai"), post=lambda *a: (200, {}))
        self.assertIn("engines.openai.price", str(e.exception))

    def test_run_judges_normalizes_and_fills_gaps_only(self):
        calls = []
        responses = {
            "https://api.openai.com/v1/responses": (200, OPENAI_BODY),
            "https://api.anthropic.com/v1/messages": (200, ANTHROPIC_BODY),
            "judge": (200, {"content": [{"type": "text", "text": json.dumps({"recommended": ["Invoicely", "Ledger Loop", "Invoicely Pro"]})}]}),
        }
        now = dt.datetime(2026, 12, 9, 10, 0)
        out = os.path.join(self.aeo, "panel")
        r = panel.run(self.config(), self.aeo, self.env("openai", "anthropic"), post=fake_post(responses, calls), now=now, out_dir=out)
        self.assertEqual(r["week"], "2026-12-07")
        self.assertEqual(r["written"], 4)
        self.assertEqual(sorted(r["skipped"]), ["gemini", "perplexity"])
        with open(r["path"]) as f:
            rows = [json.loads(l) for l in f]
        oa = next(x for x in rows if x["engine"] == "openai" and x["key"] == "best")
        self.assertTrue(oa["own_retrieved"])
        self.assertFalse(oa["own_cited"])
        self.assertTrue(oa["own_named"])
        self.assertEqual(oa["recommended"], ["Invoicely Pro", "Ledgerloop"])
        self.assertEqual(oa["own_position"], 2)
        self.assertAlmostEqual(oa["cost_usd"], 1000 / 1e6 + 1000 / 1e6 + 0.01)
        judge_body = next(b for u, b in calls if "output_config" in b)
        self.assertEqual(judge_body["output_config"]["format"]["type"], "json_schema")
        self.assertNotIn("tool_choice", judge_body)
        calls.clear()
        r2 = panel.run(self.config(), self.aeo, self.env("openai", "anthropic"), post=fake_post(responses, calls), now=now, out_dir=out)
        self.assertEqual((r2["written"], calls), (0, []))
        report = panel.report(r["path"])
        self.assertIn("| openai | 2 of 2 | 0 | 2 | 2 of 2 | 0 |", report)

    def test_account_refusal_stops_that_engine_and_saves_nothing(self):
        responses = {"https://api.perplexity.ai/v1/agent": (402, {"error": {"message": "no credit"}}),
                     "https://generativelanguage.googleapis.com/v1beta/interactions": (200, GEMINI_BODY),
                     "judge": (200, {"content": [{"type": "text", "text": "{\"recommended\": [\"Billstack\"]}"}]})}
        r = panel.run(self.config(), self.aeo, self.env("perplexity", "gemini", "anthropic"), post=fake_post(responses, []),
                      engines=["perplexity", "gemini"], out_dir=os.path.join(self.aeo, "panel"))
        self.assertIn("402", r["refused"]["perplexity"])
        with open(r["path"]) as f:
            rows = [json.loads(l) for l in f]
        self.assertEqual({x["engine"] for x in rows}, {"gemini"})
        self.assertEqual(rows[0]["recommended"], ["Billstack"])

    def test_dollar_cap_stops_the_run(self):
        expensive = dict(OPENAI_BODY, usage={"input_tokens": 6_000_000, "output_tokens": 0})
        responses = {"https://api.openai.com/v1/responses": (200, expensive), "judge": (500, {})}
        r = panel.run(self.config(), self.aeo, self.env("openai"), post=fake_post(responses, []), out_dir=os.path.join(self.aeo, "panel"))
        self.assertEqual(r["stopped"], "dollar cap")
        self.assertEqual(r["written"], 1)


class FactsAndBraveTest(unittest.TestCase):
    def test_facts_drift(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "facts.md")
            with open(path, "w") as f:
                f.write("## Current\n\n| Fact | Value |\n|---|---|\n| price-starter | $39 a month |\n| trial | 14-day free trial |\n\n"
                        "## Retired\n\n| Fact | Old value | Retired on |\n|---|---|---|\n| price-starter | $29 a month | 2026-11-01 |\n\n"
                        "## Pages\n\n| Page | Facts |\n|---|---|\n| https://a.example/pricing | all |\n| https://a.example/llms.txt | trial |\n")
            current, retired, pages = facts_drift.load(path)
            texts = {"https://a.example/pricing": "Starter: $39 a month. 14-day  free trial.",
                     "https://a.example/llms.txt": "Pricing: $29 a month",
                     "https://dir.example/ledgerloop": "Ledgerloop, from $29 a month"}
            findings = facts_drift.check(current, retired, pages, ["https://dir.example/ledgerloop"], fetch=texts.get)
            problems = [p for _, p in findings]
            self.assertEqual(len(findings), 3)
            self.assertIn("does not say trial: 14-day free trial", problems)
            self.assertIn("still says the retired price-starter: $29 a month", problems)
            self.assertIn("listing still says the retired price-starter: $29 a month", problems)
        finally:
            shutil.rmtree(tmp)

    def test_brave_rank(self):
        urls = brave_rank.search("q", "k", get=lambda q: ["https://reddit.example/x", "https://www.ledgerloop.example/guide"])
        self.assertEqual(brave_rank.rank(urls, "ledgerloop.example"), 2)
        self.assertIsNone(brave_rank.rank(["https://other.example"], "ledgerloop.example"))


if __name__ == "__main__":
    unittest.main()
