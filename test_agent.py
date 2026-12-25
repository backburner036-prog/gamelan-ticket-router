import os
import tempfile
import unittest

from agent import classify, priority, route_ticket, Tracer, main


class TestRouter(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(classify("refund my invoice payment"), "billing")
        self.assertEqual(classify("login error crash"), "technical")
        self.assertEqual(classify("hello there"), "general")

    def test_priority(self):
        self.assertEqual(priority("urgent, production down"), "P1")
        self.assertEqual(priority("whenever"), "P3")

    def test_broken_tool_falls_back(self):
        tr = Tracer(use_llm=False)
        r = route_ticket({"id": "X", "body": "refund invoice"}, tr, broken=True)
        self.assertEqual(r["queue"], "billing")
        self.assertTrue(any(s["status"] == "error" for s in tr.spans))
        self.assertTrue(any("draft_reply_fallback" in s["name"] for s in tr.spans))
        self.assertTrue(any(s["op"] == "gen_ai.invoke_agent" for s in tr.spans))

    def test_main_summary_offline(self):
        with tempfile.TemporaryDirectory() as d:
            rep = main(use_llm=False, out=os.path.join(d, "traces.json"))
        self.assertEqual(rep["summary"]["tickets"], 4)
        self.assertEqual(rep["summary"]["errors"], 1)
        self.assertEqual(rep["summary"]["llm_calls"], 0)


if __name__ == "__main__":
    unittest.main()
