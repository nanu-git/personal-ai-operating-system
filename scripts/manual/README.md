# Manual check scripts

These are interactive/live checks (they need Ollama, the MCP server,
or real documents), not automated tests. Automated tests live in
`tests/` and run with `pytest`.

Run a manual check from the project root:

```bash
PYTHONPATH=. python scripts/manual/check_orchestrator.py
```
