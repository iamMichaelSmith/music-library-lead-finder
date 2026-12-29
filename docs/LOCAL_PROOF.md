# Local verification notes

Commands used to verify this workspace:

```bash
python3 -m pip install -r requirements.txt
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
pytest -q
python3 -m ruff check .
python3 -m black --check .
```

Automated coverage in `tests/test_core.py` focuses on:

- stripping tracking parameters from query strings
- normalizing URLs consistently
- rejecting placeholder emails
- scoring obvious music-library pages above the confidence threshold
