# Gamelan Ticket Router

An OpenClaw workflow that turns a batch of support tickets into a traced
review queue: classify, prioritise, draft a reply, and let a human approve
every send. Built for the DEV OpenClaw Challenge Round 2, Workshop Wonders
track.


## What it does

1. **Classify** each ticket: billing / technical / account / general.
2. **Prioritise**: P1 when a ticket says urgent, down, blocked, or
   production; P3 otherwise.
3. **Draft** a first reply. The agent never sends it; a human approves.
4. **Trace** every step: latency, token estimate, cost estimate, status.
5. **Fall back, don't crash**: if the draft tool breaks mid-batch, the
   error is recorded as a span and a fallback path produces the reply.

## Demo

`demo.mp4` in this repo is a 42-second animated demo: tickets fly in,
sort into queue columns, the draft tool is deliberately broken on the
refund ticket, and the fallback recovers the batch.

## How OpenClaw is used

Packaged as an OpenClaw skill (`SKILL.md`) plus a runnable core
(`agent.py`):

- Trigger: a new batch of tickets (file or message).
- Steps: classify (model step) -> priority (tool) -> draft reply (tool,
  with fallback) -> queue summary back to the operator.
- State: each ticket carries queue, priority, draft, and trace ID.
- Guardrail: draft-and-route only; sending is a human action.

Honest scope: the runnable core executes the workflow locally with a
deterministic rule-based classifier and mock tickets, so the run is
reproducible at $0 with no API keys. It is the workflow definition and
its traced execution, ready to wire to a live model step.

## Run it

```bash
python3 agent.py        # writes traces.json, prints the queue summary
python3 -m unittest -v  # 4 tests, including the fallback test
```

Expected summary: 4 tickets, 13 spans, 1 injected error, 65 estimated
tokens, $0.00 estimated cost.

No secrets or network needed. If `SENTRY_DSN` is set and `sentry_sdk`
is installed, spans are also sent to Sentry Agent Tracing; otherwise
traces stay in `traces.json`.

## License

MIT
