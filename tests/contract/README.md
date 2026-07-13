# Contract tests

Validate OpenAPI, events, examples, provider responses, and consumer assumptions.
A contract PR should fail if it introduces an undocumented breaking change or an
example that does not satisfy its schema.

## Current validation

```bash
python -m venv .venv
.venv/bin/python -m pip install -r tests/contract/requirements.txt
.venv/bin/python scripts/validate_contracts.py
```

`requirements.txt` pins the contract tooling independently of future app and
service dependencies. Provider and generated-client contract tests should be
added here after their first implementations exist.

The `Contract validation` GitHub Actions check runs automatically when a pull
request changes contracts, fixtures, the validator, or its dependencies. Require
that check in branch protection once the repository is connected to GitHub.
