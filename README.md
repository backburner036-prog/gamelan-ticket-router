# Gamelan Ticket Router

Docs: [FAQ](FAQ.md) · [AGENTS.md](AGENTS.md) · [CHANGELOG](CHANGELOG.md)

[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

A small support-ticket agent traced end to end with **Sentry Agent Tracing**,
built for the DEV Sentry Agent Tracing Challenge. Named after the gamelan
ensembles of Indonesia: every instrument has one job, and the whole thing
only works when each part lands on time.

## What it does

For each (mock) support ticket:

1. **Classify** with a real LLM call — Nemotron 3.5 Lightning on a free,
   OpenAI-compatible, no-key endpoint (`billing` / `technical` / `account` /
   `general`). If the endpoint is unreachable, the chat span is marked error
   and a rule-based classifier tool takes over.
2. **Prioritise** with a tool call (P1 for urgent/production/blocked…).
3. **Draft** a reply with a tool call. The agent never sends; a human
   approves every reply.
4. **Fall back, don't crash**: one draft tool call is deliberately broken;
   the error span stays in the trace and a fallback span produces the reply.

## Tracing

Manual instrumentation following Sentry's Agent Tracing conventions
(<https://docs.sentry.io/platforms/python/agent-tracing/manual-instrumentation__v2.x>):

```
gen_ai.invoke_agent  invoke_agent Gamelan Ticket Router   (per ticket)
├── gen_ai.chat            chat nvidia/nemotron-3.5-lightning:free
├── gen_ai.execute_tool    execute_tool priority_tool
├── gen_ai.execute_tool    execute_tool draft_reply_tool
└── gen_ai.execute_tool    execute_tool draft_reply_fallback  (only on failure)
```

Attributes: `gen_ai.operation.name`, `gen_ai.provider.name`,
`gen_ai.request.model` / `gen_ai.response.model`,
`gen_ai.usage.input_tokens` / `gen_ai.usage.output_tokens` (from the
provider response `usage`, never estimated), `error.type` on failures.
One transaction per batch, so spans are never orphaned.

Measured live run (25 Dec 2026): 4 tickets, 17 spans, 1 error span,
4/4 classifications correct, 241 input + 1,534 output = 1,775 tokens,
$0.00 cost, chat latency 16.4–34.6 s per ticket vs <0.02 ms per tool span.
Full data in `traces.json`; write-up in `POST-DEV.md`.

## Demo

`demo.mp4` is a 42-second animated demo: tickets sort into queue columns,
the draft tool breaks on the refund ticket, the fallback recovers the batch.

## Run it

```bash
python3 agent.py                  # live LLM run, writes traces.json
OFFLINE=1 python3 agent.py        # rule classifier only, no network
python3 -m unittest -v            # 4 tests, fully offline

pip install -r requirements.txt   # sentry-sdk 2.x, only to send to Sentry
SENTRY_DSN=<your-dsn> python3 agent.py
```

Env overrides: `LLM_BASE_URL`, `LLM_MODEL`, `LLM_PROVIDER`, `LLM_API_KEY`
(optional). No secrets are required for the default run.

Honest scope: tickets are mock data and the model endpoint is a free tier;
the instrumentation, failure handling, and measured numbers are real.

## License

MIT

**Docs:** [Development guide](docs/DEVELOPMENT.md)

**Docs:** [Troubleshooting](docs/TROUBLESHOOTING.md)
