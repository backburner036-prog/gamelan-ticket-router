#!/usr/bin/env python3
"""Gamelan Ticket Router: a small agent traced with Sentry Agent Tracing.

Each ticket runs as one agent invocation:
  gen_ai.invoke_agent  (per ticket, inside one transaction per batch)
    |- gen_ai.chat           real LLM classification (free, no-key endpoint)
    |- gen_ai.execute_tool   priority_tool
    |- gen_ai.execute_tool   draft_reply_tool (one injected failure)
    `- gen_ai.execute_tool   draft_reply_fallback (only after that failure)

Span ops/attributes follow Sentry's manual Agent Tracing instrumentation
(gen_ai.operation.name, gen_ai.provider.name, gen_ai.request.model,
gen_ai.usage.input_tokens / output_tokens, error.type):
https://docs.sentry.io/platforms/python/agent-tracing/manual-instrumentation__v2.x

Token counts come from the provider response `usage` object, never estimated.
If the LLM endpoint is unreachable the run degrades honestly: the chat span is
marked error and a rule-based classifier tool span takes over, so the trace
shows the failure instead of hiding it.

Env:
  SENTRY_DSN   if set (and sentry-sdk 2.x installed) spans go to Sentry too
  LLM_BASE_URL OpenAI-compatible base (default: Kilo free gateway, no key)
  LLM_MODEL    default nvidia/nemotron-3.5-lightning:free
  LLM_API_KEY  optional, only if your endpoint needs one
  OFFLINE=1    skip the LLM, rule classifier only (tests / no network)
No secrets are required to run the demo.
"""
import hashlib
import json
import os
import time
import urllib.request

QUEUES = {
    "billing": ["invoice", "refund", "charge", "payment", "bill"],
    "technical": ["error", "crash", "bug", "login", "timeout", "500"],
    "account": ["password", "email", "profile", "delete account"],
}
URGENT = ["urgent", "down", "cannot", "blocked", "asap", "production"]
AGENT_NAME = "Gamelan Ticket Router"
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://ai-gateway.kilo.ai/api/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "nvidia/nemotron-3.5-lightning:free")
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "kilo")


def classify(text):
    """Deterministic rule classifier: fallback path + offline mode."""
    low = text.lower()
    scores = {q: sum(w in low for w in words) for q, words in QUEUES.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else "general"


def priority(text):
    low = text.lower()
    return "P1" if any(w in low for w in URGENT) else "P3"


def draft_reply(queue, prio):
    return f"[{prio}] Routed to {queue}. We are on it; first update within 4 business hours."


def llm_classify(text, timeout=90):
    """One real chat completion. Returns (queue, usage_dict, response_model)."""
    prompt = (
        "Classify this support ticket into exactly one queue: "
        "billing, technical, account, or general. "
        'Reply with only JSON: {"queue": "<queue>"}\n\nTicket: ' + text
    )
    body = json.dumps({
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1000,
        "temperature": 0,
    }).encode()
    headers = {"Content-Type": "application/json"}
    if os.environ.get("LLM_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["LLM_API_KEY"]
    req = urllib.request.Request(
        LLM_BASE_URL.rstrip("/") + "/chat/completions", data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    content = data["choices"][0]["message"]["content"] or ""
    queue = None
    try:
        queue = json.loads(content[content.index("{"):content.rindex("}") + 1])["queue"]
    except Exception:
        for q in list(QUEUES) + ["general"]:
            if q in content.lower():
                queue = q
                break
    if queue not in list(QUEUES) + ["general"]:
        raise ValueError(f"unparseable LLM classification: {content[:120]!r}")
    usage = data.get("usage") or {}
    return queue, usage, data.get("model", LLM_MODEL)


class Span:
    """Context manager: times the real work, mirrors to Sentry if configured."""

    def __init__(self, tracer, op, name, attrs=None, parent=None):
        self.tracer, self.op, self.name = tracer, op, name
        self.attrs = dict(attrs or {})
        self.parent = parent
        self.sentry_span = None
        self.status, self.error = "ok", None

    def __enter__(self):
        self.t0 = time.perf_counter()
        if self.tracer.sentry is not None:
            parent = self.parent.sentry_span if self.parent else self.tracer.transaction
            if parent is not None:
                self.sentry_span = parent.start_child(op=self.op, description=self.name)
                for k, v in self.attrs.items():
                    self.sentry_span.set_data(k, v)
        return self

    def set(self, **attrs):
        self.attrs.update(attrs)
        if self.sentry_span is not None:
            for k, v in attrs.items():
                self.sentry_span.set_data(k, v)

    def __exit__(self, exc_type, exc, tb):
        dur_ms = round((time.perf_counter() - self.t0) * 1000, 3)
        if exc is not None:
            self.status, self.error = "error", str(exc)
            self.set(**{"error.type": exc_type.__name__})
        rec = {"op": self.op, "name": self.name, "duration_ms": dur_ms,
               "status": self.status, "attributes": self.attrs}
        if self.error:
            rec["error"] = self.error
        self.tracer.spans.append(rec)
        if self.sentry_span is not None:
            self.sentry_span.set_status("internal_error" if exc else "ok")
            self.sentry_span.finish()
        return False


class Tracer:
    def __init__(self, use_llm=None):
        self.spans = []
        self.transaction = None
        self.sentry = None
        self.use_llm = (os.environ.get("OFFLINE") != "1") if use_llm is None else use_llm
        dsn = os.environ.get("SENTRY_DSN", "")
        if dsn:
            try:
                import sentry_sdk
                sentry_sdk.init(dsn=dsn, traces_sample_rate=1.0)
                self.sentry = sentry_sdk
            except Exception as e:
                self.spans.append({"op": "sentry.init", "name": "sentry.init",
                                   "duration_ms": 0, "status": "error",
                                   "attributes": {}, "error": str(e)})

    def span(self, op, name, attrs=None, parent=None):
        return Span(self, op, name, attrs, parent)

    def batch(self):
        tracer = self

        class _Batch:
            def __enter__(self):
                if tracer.sentry is not None:
                    tracer.transaction = tracer.sentry.start_transaction(
                        op="gen_ai.invoke_agent", name="gamelan_ticket_router")
                return tracer

            def __exit__(self, *exc):
                if tracer.transaction is not None:
                    tracer.transaction.finish()
                    tracer.transaction = None
                return False

        return _Batch()


def route_ticket(ticket, tracer, broken=False):
    text = ticket["body"]
    agent_attrs = {"gen_ai.operation.name": "invoke_agent",
                   "gen_ai.agent.name": AGENT_NAME,
                   "ticket.id": ticket["id"]}
    with tracer.span("gen_ai.invoke_agent", f"invoke_agent {AGENT_NAME}",
                     agent_attrs) as agent_span:
        queue, source = None, None
        if tracer.use_llm:
            chat_attrs = {"gen_ai.operation.name": "chat",
                          "gen_ai.provider.name": LLM_PROVIDER,
                          "gen_ai.request.model": LLM_MODEL}
            try:
                with tracer.span("gen_ai.chat", f"chat {LLM_MODEL}",
                                 chat_attrs, parent=agent_span) as chat:
                    queue, usage, resp_model = llm_classify(text)
                    chat.set(**{
                        "gen_ai.response.model": resp_model,
                        "gen_ai.usage.input_tokens": usage.get("prompt_tokens"),
                        "gen_ai.usage.output_tokens": usage.get("completion_tokens"),
                        "gen_ai.usage.total_tokens": usage.get("total_tokens"),
                        "gen_ai.cost_usd": 0.0,
                        "ticket.queue": queue,
                    })
                source = "llm"
            except Exception:
                queue = None
        if queue is None:
            with tracer.span("gen_ai.execute_tool", "execute_tool rule_classifier_fallback",
                             {"gen_ai.operation.name": "execute_tool",
                              "gen_ai.tool.name": "rule_classifier_fallback"},
                             parent=agent_span) as tool:
                queue = classify(text)
                tool.set(**{"ticket.queue": queue})
            source = "rule_fallback"

        with tracer.span("gen_ai.execute_tool", "execute_tool priority_tool",
                         {"gen_ai.operation.name": "execute_tool",
                          "gen_ai.tool.name": "priority_tool"},
                         parent=agent_span) as tool:
            prio = priority(text)
            tool.set(**{"ticket.priority": prio})

        def _draft():
            if broken:
                raise ValueError("template key 'queue_name' missing (injected fault)")
            return draft_reply(queue, prio)

        try:
            with tracer.span("gen_ai.execute_tool", "execute_tool draft_reply_tool",
                             {"gen_ai.operation.name": "execute_tool",
                              "gen_ai.tool.name": "draft_reply_tool"},
                             parent=agent_span):
                reply = _draft()
        except ValueError:
            with tracer.span("gen_ai.execute_tool", "execute_tool draft_reply_fallback",
                             {"gen_ai.operation.name": "execute_tool",
                              "gen_ai.tool.name": "draft_reply_fallback"},
                             parent=agent_span):
                reply = draft_reply(queue, prio)

    return {"id": ticket["id"], "queue": queue, "priority": prio, "reply": reply,
            "classified_by": source,
            "trace_id": hashlib.sha256(ticket["id"].encode()).hexdigest()[:16]}


TICKETS = [
    {"id": "T-1", "body": "Urgent: production login error 500, users blocked"},
    {"id": "T-2", "body": "Please refund this invoice, double charge on my payment"},
    {"id": "T-3", "body": "How do I change the email on my profile?"},
    {"id": "T-4", "body": "The gamelan rehearsal schedule page looks great, thanks!"},
]


def main(use_llm=None, out="traces.json"):
    tracer = Tracer(use_llm=use_llm)
    t0 = time.perf_counter()
    with tracer.batch():
        results = [route_ticket(t, tracer, broken=(t["id"] == "T-2")) for t in TICKETS]
    chats = [s for s in tracer.spans if s["op"] == "gen_ai.chat"]
    ok_chats = [s for s in chats if s["status"] == "ok"]
    summary = {
        "tickets": len(results),
        "spans": len(tracer.spans),
        "errors": sum(s["status"] == "error" for s in tracer.spans),
        "model": LLM_MODEL if tracer.use_llm else "offline-rule-classifier",
        "provider": LLM_PROVIDER if tracer.use_llm else None,
        "llm_calls": len(chats),
        "llm_failures": len(chats) - len(ok_chats),
        "input_tokens": sum(s["attributes"].get("gen_ai.usage.input_tokens") or 0
                            for s in ok_chats),
        "output_tokens": sum(s["attributes"].get("gen_ai.usage.output_tokens") or 0
                             for s in ok_chats),
        "total_tokens": sum(s["attributes"].get("gen_ai.usage.total_tokens") or 0
                            for s in ok_chats),
        "cost_usd": 0.0,
        "total_latency_ms": round((time.perf_counter() - t0) * 1000, 1),
        "sentry_live": tracer.sentry is not None,
    }
    report = {"results": results, "spans": tracer.spans, "summary": summary}
    with open(out, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(summary, indent=2))
    for r in results:
        print(r["id"], r["queue"], r["priority"], r["classified_by"], r["trace_id"])
    return report


if __name__ == "__main__":
    main()
