---
name: gamelan-ticket-router
description: OpenClaw workflow that routes mock support tickets to billing/technical/account/general queues with priority, a draft reply, and a full trace of every model and tool step. Use for the DEV OpenClaw Challenge Round 2 Workshop Wonders track.
---

# Gamelan Ticket Router (OpenClaw workflow)

## What it does
Turns a pile of mock support tickets into a review queue: each ticket is
classified, prioritised, and given a draft reply. Every model/tool step is
traced (latency, token estimate, status), and a broken draft tool falls
back instead of crashing the run.

## Run
```bash
python3 agent.py        # writes traces.json, prints summary
python3 -m unittest -v  # tests
```

## OpenClaw wiring
- Trigger: a new batch of tickets (file or message).
- Steps: classify (model step) -> priority (tool) -> draft reply (tool,
  with fallback) -> post the queue summary back to the operator.
- Guardrail: the agent only drafts and routes; a human approves sends.
