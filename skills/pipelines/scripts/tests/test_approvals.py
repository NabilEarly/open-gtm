import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import approvals  # noqa: E402


def p(text, count=10):
    r = approvals.parse(text, count)
    return {k: r[k] for k in ("send", "hold", "reject")}


class SameGrammarAsTheSendingScript(unittest.TestCase):
    def test_cases_shared_with_the_apps_script(self):
        self.assertEqual(p("send 1-4, 7"), {"send": [1, 2, 3, 4, 7], "hold": [], "reject": []})
        self.assertEqual(p("send 1" + chr(0x2013) + "3")["send"], [1, 2, 3])
        self.assertEqual(p("send 1 to 3 and 5")["send"], [1, 2, 3, 5])
        self.assertEqual(p("Send #2 and #4")["send"], [2, 4])
        self.assertEqual(p("send all", 3)["send"], [1, 2, 3])
        self.assertEqual(p("all except 3", 5), {"send": [1, 2, 4, 5], "hold": [3], "reject": []})
        self.assertEqual(p("send all but 2-3, 5", 6), {"send": [1, 4, 6], "hold": [2, 3, 5], "reject": []})
        self.assertEqual(p("don't send 2"), {"send": [], "hold": [2], "reject": []})
        self.assertEqual(p("Don't send 3. Send 1-2"), {"send": [1, 2], "hold": [3], "reject": []})
        self.assertEqual(p("send 1-4 and not 2"), {"send": [1, 3, 4], "hold": [2], "reject": []})
        self.assertEqual(p("send 1. Also 3")["send"], [1, 3])
        self.assertEqual(p("send 1, 3, thanks all")["send"], [1, 3])
        self.assertEqual(p("reject 5, send 1"), {"send": [1], "hold": [], "reject": [5]})
        self.assertEqual(p("yes 1-2")["send"], [1, 2])
        self.assertEqual(p("1-2, 4")["send"], [1, 2, 4])
        self.assertEqual(p("thanks, looks good"), {"send": [], "hold": [], "reject": []})
        self.assertEqual(p("no thanks"), {"send": [], "hold": [], "reject": []})
        self.assertEqual(p("send 12, 3", 5)["send"], [3])

    def test_own_words_only(self):
        self.assertEqual(approvals.own_words("send 2\n\nOn Tue, Dec 8, 2026 Maya wrote:\n> send all"), "send 2")
        self.assertEqual(approvals.own_words("send 1\n-- open-gtm queue --\n1. An item"), "send 1")
        self.assertEqual(approvals.own_words("send 3\r\nFrom: Maya R\r\nSent: Tuesday\r\nsend all"), "send 3")
        self.assertEqual(approvals.own_words("> quoted\nkeep"), "keep")
        self.assertEqual(p("send 2\n> send all")["send"], [2])


class QueueExtras(unittest.TestCase):
    def test_posted_and_edits(self):
        r = approvals.parse("send 1-3\nposted 4\nedit 5: Thanks, fixed in 2.1. Closing.\nskip 2", 6)
        self.assertEqual(r["send"], [1, 3, 5])
        self.assertEqual(r["hold"], [2])
        self.assertEqual(r["posted"], [4])
        self.assertEqual(r["edits"], {"5": "Thanks, fixed in 2.1. Closing."})

    def test_edit_out_of_range_is_ignored(self):
        r = approvals.parse("edit 9: something", 3)
        self.assertEqual(r["edits"], {})
        self.assertEqual(r["send"], [])

    def test_later_clause_wins(self):
        self.assertEqual(p("send 1-3. reject 2")["reject"], [2])
        self.assertEqual(p("reject 2. send 2")["send"], [2])


if __name__ == "__main__":
    unittest.main()
