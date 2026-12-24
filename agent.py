#!/usr/bin/env python3
"""Gamelan Ticket Router: a small traced agent.

Routes mock support tickets through model/tool steps and records a span
for every step (latency, token estimate, cost estimate, status).
If SENTRY_DSN is set and sentry_sdk is installed, spans are also sent to
Sentry Agent Tracing; otherwise traces are exported to traces.json.
No secrets are required to run the demo.
"""
import json, os, time, hashlib

QUEUES = {
    "billing": ["invoice", "refund", "charge", "payment", "bill"],
    "technical": ["error", "crash", "bug", "login", "timeout", "500"],
    "account": ["password", "email", "profile", "delete account"],
}
URGENT = ["urgent", "down", "cannot", "blocked", "asap", "production"]

def est_tokens(text): return max(1, len(text) // 4)

class Tracer:
    def __init__(self):
        self.spans = []
        self.dsn = os.environ.get("SENTRY_DSN", "")
        self.sentry = None
        if self.dsn:
            try:
                import sentry_sdk
                sentry_sdk.init(dsn=self.dsn, traces_sample_rate=1.0)
                self.sentry = sentry_sdk
            except Exception as e:  # keep demo running, record the failure
                self.spans.append({"op": "sentry.init", "status": "error", "error": str(e)})
    def span(self, op, name, fn, **attrs):
        t0 = time.perf_counter()
        status, result, error = "ok", None, None
        try:
            result = fn()
        except Exception as e:
            status, error = "error", str(e)
        dur_ms = round((time.perf_counter() - t0) * 1000, 3)
        rec = {"op": op, "name": name, "duration_ms": dur_ms, "status": status, **attrs}
        if error: rec["error"] = error
        self.spans.append(rec)
        if self.sentry:
            with self.sentry.start_span(op=op, description=name) as s:
                for k, v in attrs.items(): s.set_data(k, v)
        if error: raise RuntimeError(error)
        return result

def classify(text):
    low = text.lower()
    scores = {q: sum(w in low for w in words) for q, words in QUEUES.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else "general"

def priority(text):
    low = text.lower()
    return "P1" if any(w in low for w in URGENT) else "P3"

def draft_reply(queue, prio):
    return f"[{prio}] Routed to {queue}. We are on it; first update within 4 business hours."

def route_ticket(ticket, tracer, broken=False):
    text = ticket["body"]
    queue = tracer.span("ai.chat", "classify_ticket", lambda: classify(text),
                        **{"ai.model": "local-rule-model", "ai.input_tokens": est_tokens(text),
                           "ai.output_tokens": 4, "ai.cost_usd": 0.0})
    prio = tracer.span("tool.call", "priority_tool", lambda: priority(text))
    def _draft():
        if broken: raise ValueError("template key 'queue_name' missing (injected fault)")
        return draft_reply(queue, prio)
    try:
        reply = tracer.span("tool.call", "draft_reply_tool", _draft)
    except RuntimeError:
        # Fixed path: fall back instead of crashing the whole run.
        reply = tracer.span("tool.call", "draft_reply_fallback",
                            lambda: draft_reply(queue, prio))
    return {"id": ticket["id"], "queue": queue, "priority": prio, "reply": reply,
            "trace_id": hashlib.sha256(ticket["id"].encode()).hexdigest()[:16]}

TICKETS = [
    {"id": "T-1", "body": "Urgent: production login error 500, users blocked"},
    {"id": "T-2", "body": "Please refund this invoice, double charge on my payment"},
    {"id": "T-3", "body": "How do I change the email on my profile?"},
    {"id": "T-4", "body": "The gamelan rehearsal schedule page looks great, thanks!"},
]

def main():
    tracer = Tracer()
    results = [route_ticket(t, tracer, broken=(t["id"] == "T-2")) for t in TICKETS]
    total_tokens = sum(s.get("ai.input_tokens", 0) + s.get("ai.output_tokens", 0)
                       for s in tracer.spans)
    report = {"results": results, "spans": tracer.spans,
              "summary": {"tickets": len(results), "spans": len(tracer.spans),
                          "errors": sum(s["status"] == "error" for s in tracer.spans),
                          "est_tokens": total_tokens, "est_cost_usd": 0.0,
                          "sentry_live": bool(tracer.sentry)}}
    with open("traces.json", "w") as f: json.dump(report, f, indent=2)
    print(json.dumps(report["summary"], indent=2))
    for r in results: print(r["id"], r["queue"], r["priority"], r["trace_id"])
    return report

if __name__ == "__main__":
    main()
