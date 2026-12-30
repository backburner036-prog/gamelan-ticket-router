# Troubleshooting — gamelan-ticket-router

OpenClaw workflow that turns ticket chaos into a traced review queue (DEV OpenClaw Challenge Round 2, Workshop Wonders)

## First checks

- Confirm you are on the default branch (`main`) and have the latest changes.
- Read the README setup section end to end before changing code; most failures are a skipped setup step.
- Never paste secrets, tokens, private keys, or `.env` contents into an issue, log, or chat. Redact them first.

## Stack notes

- Python — use a fresh virtual environment and the Python version named in CI/README.

## Reproduce CI locally

CI in this repository runs:

```bash
python -m unittest test_agent -v
```

If a check fails locally and in CI with the same output, fix that first. If it only fails in CI, compare versions (runtime, OS, dependency lockfile) between your machine and the workflow file under `.github/workflows/`.

## Repository layout

- `.github`
- `AGENTS.md`
- `CHANGELOG.md`
- `FAQ.md`
- `LICENSE`
- `README.md`
- `__pycache__`
- `agent.py`
- `demo.mp4`
- `docs`
- `make_demo_v2.py`
- `requirements.txt`
- `test_agent.py`
- `traces.json`

## Still stuck?

Open an issue with: what you ran, what you expected, the exact error output (secrets redacted), and your OS/runtime versions. Small, reproducible reports get fixed fastest.

## Documentation

- [README](../README.md)
- [Development](DEVELOPMENT.md)
- [FAQ](../FAQ.md)
- [Agent guide](../AGENTS.md)
- [Changelog](../CHANGELOG.md)
