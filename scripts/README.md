# Repository scripts

Reserved for small, portable helpers used by multiple workstreams or CI, such as
contract validation and affected-component checks. Component-specific scripts
stay with their component.

Every script must fail on errors, provide `--help` or usage text, avoid printing
secrets, and be callable through a documented stable command. Do not add a wrapper
that only hides a single obvious tool invocation.

## Contract validation

From the repository root:

```bash
python -m venv .venv
.venv/bin/python -m pip install -r tests/contract/requirements.txt
.venv/bin/python scripts/validate_contracts.py --verbose
```

The validator checks the OpenAPI document, every event JSON Schema, all declared
valid examples, all deliberately invalid examples, and a few cross-field score
invariants that JSON Schema cannot express directly.
