# Local Proof

## Verification completed in this workspace

- `python -m pip install -r requirements.txt` ✅
- `python -m pip install -r requirements-dev.txt` ✅
- `python -m pytest -q` ✅

## Current automated coverage

The existing test suite currently focuses on core URL normalization and lead-quality heuristics in `tests/test_core.py`:

- strips tracking parameters from query strings
- normalizes URLs consistently
- rejects placeholder emails
- scores obvious music-library pages above the confidence threshold

## Recruiter-facing takeaway

This is not just a crawler concept. The repo now has a reproducible local verification path using pytest, which makes the heuristics portion easier for employers to trust and discuss.
