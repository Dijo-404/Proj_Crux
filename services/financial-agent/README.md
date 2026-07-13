# Financial agent

The financial agent is Crux's internal, synchronous financial-health inference
provider. It accepts a versioned snapshot of normalized aggregate features and
returns four component scores, an overall score, uncertainty, machine-readable
factors, and the exact model/input provenance used.

> **Current status:** engineering reference baseline. Version `0.1.0` is a
> deterministic prior-shrinkage scorer for API, orchestration, and guardrail
> testing. It is not trained on MSME outcomes and must not be used for lending
> approval, denial, pricing, or underwriting.

- **Owner:** financial-model lead
- **Primary consumer:** orchestrator
- **API:** [`financial-agent-v1.yaml`](../../contracts/openapi/financial-agent-v1.yaml)
- **Model card:** [`model-card.md`](../../ml/artifacts/financial-health-reference-v0.1.0/model-card.md)

## Boundary

```mermaid
flowchart LR
    O[Orchestrator] -->|consent attestation + feature snapshot| G[Input guardrails]
    G --> S[Reference scorer]
    S --> P[Output invariants]
    P -->|score facts + uncertainty| O
    M[Release harness] --> G
```

This service owns normalized financial measures, missingness behavior,
uncertainty, model metadata, and score-factor facts. It does not own workflow
state, consent lifecycle, provider retrieval, industry benchmarks, fraud
signals, natural-language explanations, persistence, or the final multi-agent
score. Other services must use the HTTP contract and must not import this
service's Python modules.

## Run locally

Requirements: Python 3.12–3.14 and `uv`.

```bash
cd services/financial-agent
uv sync --locked --all-extras
export CRUX_INTERNAL_API_TOKEN="replace-with-at-least-32-random-characters"
uv run crux-financial-agent
```

The service listens on port `8080`. Liveness and readiness are public inside the
service network; inference requires `X-Crux-Internal-Token`. API docs are at
`/docs` outside production.

Generate a fresh synthetic request so consent/freshness timestamps and the
snapshot digest satisfy the guardrails:

```bash
uv run python scripts/generate_sample_request.py >/tmp/crux-financial-request.json
curl --fail-with-body http://localhost:8080/internal/v1/financial-inferences \
  -H "Content-Type: application/json" \
  -H "X-Crux-Internal-Token: $CRUX_INTERNAL_API_TOKEN" \
  --data @/tmp/crux-financial-request.json
```

## Quality and release checks

Run these from `services/financial-agent/`:

```bash
uv run ruff check src tests scripts ../../ml/evaluation/financial-agent
uv run ruff format --check src tests scripts ../../ml/evaluation/financial-agent
uv run mypy src tests scripts ../../ml/evaluation/financial-agent
uv run pytest -q
uv run python ../../ml/evaluation/financial-agent/run_reference_harness.py
uv run python scripts/export_openapi.py --check
docker build --tag crux-financial-agent:local .
```

The test suite enforces at least 90% branch-aware coverage. The harness executes
the real ASGI application with a fixed clock, verifies deterministic replay and
the manifest digest, exercises success and rejection scenarios, and enforces a
warm in-process p95 budget. That latency number is a regression signal, not a
network or production SLO.

If the HTTP schema intentionally changes, coordinate with the orchestrator owner
and API steward, update tests, then regenerate the provider-owned snapshot:

```bash
uv run python scripts/export_openapi.py --write
```

## Guardrail policy

Requests fail closed unless all applicable controls pass:

- internal service authentication and a 64 KiB default body limit;
- active, business-bound, purpose-bound consent verified within 15 minutes;
- consent scopes matching every declared, non-missing data source;
- timezone-aware and internally consistent source windows no older than 90 days;
- an allowlisted feature schema with strict numeric types, bounded values,
  explicit `null` missingness, and no unknown fields;
- at least 40% feature coverage and 30% effective data quality; and
- a canonical SHA-256 digest matching the normalized feature snapshot.

Before publication, the service rejects results with non-finite or inverted
bounds, missing/duplicate components, weights that do not total one, a mismatched
health band, excessive validity, placeholder provenance, or duplicate factor
codes. Logs and Prometheus labels omit business IDs, consent IDs, features, and
score values. Validation errors never echo rejected input values.

The orchestrator remains responsible for rechecking consent immediately before
persisting or publishing a completed score.

## Configuration

| Variable                                  | Default | Constraint                    |
| ----------------------------------------- | ------- | ----------------------------- |
| `CRUX_INTERNAL_API_TOKEN`                 | none    | Required; at least 32 chars   |
| `CRUX_ENV`                                | `local` | Set `production` to hide docs |
| `CRUX_MAX_REQUEST_BYTES`                  | `65536` | 1 KiB–1 MiB                   |
| `CRUX_MAX_DATA_AGE_DAYS`                  | `90`    | 1–365 days                    |
| `CRUX_CONSENT_ATTESTATION_TTL_MINUTES`    | `15`    | 1–60 minutes                  |
| `CRUX_FUTURE_CLOCK_SKEW_SECONDS`          | `300`   | Clock tolerance               |
| `CRUX_MINIMUM_FEATURE_COVERAGE`           | `0.40`  | Greater than 0, at most 1     |
| `CRUX_MINIMUM_EFFECTIVE_DATA_QUALITY`     | `0.30`  | Greater than 0, at most 1     |
| `CRUX_SCORE_VALIDITY_DAYS`                | `90`    | 1–90 days                     |

Secrets belong in the runtime secret store, never in `.env.example`, logs,
fixtures, image layers, or Git.

## Layout and team ownership

```text
financial-agent/
├── src/crux_financial_agent/
│   ├── app.py          # HTTP/auth/metrics/error boundary
│   ├── config.py       # fail-closed runtime policy
│   ├── guardrails.py   # input and output invariants
│   ├── schemas.py      # strict internal wire models
│   └── scorer.py       # deterministic reference baseline
├── scripts/            # contract and local smoke-test tooling
├── tests/              # component and security regression tests
├── Dockerfile
├── pyproject.toml
└── uv.lock
```

The service owner should usually change only this directory. The ML owner owns
`ml/evaluation/financial-agent/` and the model-card/manifest directory. The API
steward reviews `contracts/openapi/financial-agent-v1.yaml` and fixtures. Land a
contract change before parallel consumer work to keep team branches mergeable.
