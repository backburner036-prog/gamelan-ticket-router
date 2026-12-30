# FAQ — Gamelan Ticket Router

**What is this?**
A support-ticket agent traced end to end with Sentry Agent Tracing: classify, prioritise, and draft a reply a human approves. It never sends.

**How do I run it?**
Offline tests: `python -m unittest test_agent -v` (no LLM, no network).

**Does it send replies?** Never. A human approves every draft; if the LLM endpoint is unreachable a rule-based fallback takes over.

**What licence?**
MIT. Use it, copy it, modify it — keep the copyright and licence text.
Built by AKAS — Aksara Labs.
