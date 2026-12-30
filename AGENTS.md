# AGENTS.md — Gamelan Ticket Router

Built by AKAS — Aksara Labs (https://aksaralabs.xyz). MIT licensed.

## What this is
A support-ticket agent traced end to end with Sentry Agent Tracing: classify, prioritise, and draft a reply a human approves. It never sends.

## Working here
- Read README.md first; it is the source of truth for how to run this.
- Run/verify: Offline tests: `python -m unittest test_agent -v` (no LLM, no network).
- Keep changes small and honest: no invented features, demos, or metrics.
- Never commit secrets: no API keys, tokens, passwords, or private keys.
  Configuration belongs in environment variables or a local, git-ignored
  `.env` (see `.env.example` where present).
- Update CHANGELOG.md (Unreleased) and FAQ.md when behaviour or setup changes.
- CI must be green before merging.
