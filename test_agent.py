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
        tr = Tracer()
        r = route_ticket({"id": "X", "body": "refund invoice"}, tr, broken=True)
        self.assertEqual(r["queue"], "billing")
        self.assertTrue(any(s["status"] == "error" for s in tr.spans))
        self.assertTrue(any(s["name"] == "draft_reply_fallback" for s in tr.spans))
    def test_main_summary(self):
        rep = main()
        self.assertEqual(rep["summary"]["tickets"], 4)
        self.assertEqual(rep["summary"]["errors"], 1)
        self.assertGreater(rep["summary"]["est_tokens"], 0)

if __name__ == "__main__":
    unittest.main()
