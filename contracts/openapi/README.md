# OpenAPI contracts

`bff-v1.yaml` is the client-facing source contract.
`financial-agent-v1.yaml` is the generated internal provider contract consumed
by the orchestrator. Its source models live in `services/financial-agent/`; CI
checks that the checked-in snapshot has not drifted. Generated clients and
server code do not belong here; each consumer owns its generated output and
generation command.

Every document needs an owner, version, security schemes, stable error shape,
synthetic examples, and automated validation.

Regenerate the financial-agent snapshot only with an intentional, reviewed
provider change:

```bash
cd services/financial-agent
uv run python scripts/export_openapi.py --write
```
