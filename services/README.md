# Services

Each directory is a logical ownership and deployment boundary. A service owns its
source, component tests, dependency manifest, container definition, and any
domain migrations. Services communicate through contracts and do not import one
another's internals.

| Service                 | Responsibility                                                  |
| ----------------------- | --------------------------------------------------------------- |
| `gateway/`              | Traefik routing, edge TLS, rate limits, and trusted headers     |
| `bff/`                  | Client-shaped HTTP API and response aggregation                 |
| `auth/`                 | Authentication, token lifecycle, identity, and role hooks       |
| `consent/`              | Consent purpose, scope, grant, expiry, and revocation           |
| `integration/`          | Swappable AA, GST, eKYC, OCEN, and ULI adapters                 |
| `orchestrator/`         | Score-job state, LangGraph DAG, retries, and agent coordination |
| `financial-agent/`      | Guarded financial reference scoring and uncertainty             |
| `industry-agent/`       | Sector benchmark and comparable-business retrieval              |
| `fraud-agent/`          | Anomaly signals and fraud observations                          |
| `explainability-agent/` | Grounded score factors and natural-language rendering           |
| `growth-agent/`         | Policy-bounded counterfactuals and improvement scenarios        |
| `credential-service/`   | Credential issuance, verification, expiry, and revocation       |
| `report-service/`       | Human-readable report generation and object storage             |

An implementation PR should add `src/`, `tests/`, a component README with exact
commands, and a `Dockerfile` for a deployable component. Add `migrations/` only to
a service that owns persistent data.
