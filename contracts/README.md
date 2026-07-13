# Cross-component contracts

This directory is the stable meeting point for parallel work. It contains wire
formats only, not service implementation or generated business logic.

```text
contracts/
├── openapi/       # provider-owned HTTP API descriptions
├── events/        # event envelopes and domain-event schemas
├── json-schema/   # other shared serialized structures
└── examples/      # synthetic valid and invalid payloads
```

A contract change names its provider, consumers, compatibility impact, and
version. Merge backward-compatible contracts before provider and consumer
branches begin. Follow [API and event conventions](../docs/api/conventions.md).

## Current contract

- Client API: [`openapi/bff-v1.yaml`](openapi/bff-v1.yaml)
- Event subjects and schemas: [`events/README.md`](events/README.md)
- Synthetic fixtures: [`examples/manifest.yaml`](examples/manifest.yaml)
- Version history: [`CHANGELOG.md`](CHANGELOG.md)

Validate all contracts from the repository root:

```bash
python -m venv .venv
.venv/bin/python -m pip install -r tests/contract/requirements.txt
.venv/bin/python scripts/validate_contracts.py --verbose
```

Do not edit a merged contract to match one implementation silently. Propose the
wire change first, list all affected consumers, update positive and negative
examples, and record it in the changelog.
