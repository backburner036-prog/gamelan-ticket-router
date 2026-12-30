# Development — gamelan-ticket-router

OpenClaw workflow that turns ticket chaos into a traced review queue (DEV OpenClaw Challenge Round 2, Workshop Wonders)

## Repository layout

Top-level entries in this repository:

- `.github`
- `AGENTS.md`
- `CHANGELOG.md`
- `FAQ.md`
- `LICENSE`
- `README.md`
- `__pycache__`
- `agent.py`
- `demo.mp4`
- `make_demo_v2.py`
- `requirements.txt`
- `test_agent.py`
- `traces.json`

## Stack

- Python sources present

## Checks

CI runs the following commands (taken from the workflow files in this repo):

```bash
python -m unittest test_agent -v
```

Run the same checks locally before pushing. A pull request should only be merged when CI is green.

## Documentation

- [README](../README.md)
- [FAQ](../FAQ.md)
- [Agent guide](../AGENTS.md)
- [Changelog](../CHANGELOG.md)

Architecture notes have not been split into a separate document yet; the layout above is the current source of truth.

## Safety

- Never commit secrets, tokens, private keys, or `.env` files.
- Keep changes small and describe how they were verified in the pull request.
