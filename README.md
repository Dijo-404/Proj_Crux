# Crux

Crux is a planned financial-health platform for Indian micro, small, and medium
enterprises (MSMEs). It combines consented financial data, probabilistic scoring,
industry benchmarks, explainable risk signals, and a portable signed health
credential for use by businesses and lenders.

> **Project status:** architecture, version 1 consent/scoring contracts, and a
> guarded financial-agent engineering baseline are implemented. The full
> application stack and a validated trained scoring model do not exist yet.

## What we are building

The first release is intended to:

- collect consented data through Account Aggregator, GST, and eKYC adapters;
- compute an asynchronous health score with confidence bounds;
- explain the factors that strengthen or weaken that score;
- show an MSME-friendly mobile view and a lender-focused web dashboard;
- let a user explore safe what-if scenarios; and
- issue a short-lived, cryptographically verifiable score credential.

The detailed scope and exclusions live in [the MVP scope](docs/product/mvp-scope.md).

## Planned architecture

```mermaid
flowchart LR
    M[Flutter mobile app] --> G[Gateway]
    D[Next.js lender dashboard] --> G
    G --> B[FastAPI BFF]
    B --> Q[NATS message bus]
    Q --> O[LangGraph orchestrator]
    O --> A[Scoring agents]
    A --> P[(PostgreSQL / TimescaleDB)]
    A --> R[(Redis)]
    A --> S[(Object storage)]
    I[India DPI providers] --> X[Integration service]
    X --> Q
```

This is the target shape, not a claim about what is already deployed. See the
[system overview](docs/architecture/system-overview.md) for the score flow,
service roles, and MVP technology choices.

## Repository map

| Path         | Responsibility                                              |
| ------------ | ----------------------------------------------------------- |
| `apps/`      | Flutter MSME app and Next.js lender dashboard               |
| `services/`  | Independently owned FastAPI services and scoring agents     |
| `contracts/` | OpenAPI, event, and shared JSON schemas                     |
| `packages/`  | Small reusable libraries and generated clients              |
| `ml/`        | Training, evaluation, notebooks, and model documentation    |
| `infra/`     | Local Compose, Kubernetes, Terraform, and observability     |
| `tests/`     | Cross-component contract and end-to-end tests               |
| `docs/`      | Product, architecture, development, API, security, and ADRs |
| `scripts/`   | Repository-level development and CI helpers                 |

Read [repository boundaries](docs/architecture/repository-boundaries.md) before
adding a new component. A directory is an ownership boundary, not just a way to
organize files.

## Start here

1. Read the [original technical draft](docs/initial-doc.md) for the complete
   product idea and the [documentation index](docs/README.md) for current
   working agreements.
2. Follow [getting started](docs/development/getting-started.md) to prepare a
   local checkout.
3. Claim a work item and component before writing code.
4. Use the [Git workflow](docs/development/git-workflow.md) and open a small pull
   request using the repository template.
5. Check the [definition of done](docs/development/definition-of-done.md) before
   requesting review.

The first shared contract can be validated independently:

```bash
python -m venv .venv
.venv/bin/python -m pip install -r tests/contract/requirements.txt
.venv/bin/python scripts/validate_contracts.py
```

The financial-agent reference service and ML release harness can also be run
independently:

```bash
cd services/financial-agent
uv sync --locked --all-extras
uv run pytest -q
uv run python ../../ml/evaluation/financial-agent/run_reference_harness.py
```

## Collaboration rules at a glance

- One concern and one primary component per branch.
- Branch from an up-to-date `main`; use names such as
  `feat/financial-agent-42-score-endpoint`.
- Agree on changes under `contracts/` before implementing them in multiple
  components.
- Do not import another service's source code. Integrate through a versioned API
  or event contract.
- Keep migrations with the service that owns the data.
- Avoid drive-by edits to root configuration, shared packages, and lockfiles.
- Use squash merges after review and required checks pass.

No workflow can guarantee zero merge conflicts, but these boundaries keep most
parallel work in separate files and make the remaining shared changes visible
early. Full instructions are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Key documents

- [Architecture overview](docs/architecture/system-overview.md)
- [Repository and ownership boundaries](docs/architecture/repository-boundaries.md)
- [BFF OpenAPI v1](contracts/openapi/bff-v1.yaml)
- [Financial-agent guide](services/financial-agent/README.md)
- [Financial-agent OpenAPI v1](contracts/openapi/financial-agent-v1.yaml)
- [Reference model card](ml/artifacts/financial-health-reference-v0.1.0/model-card.md)
- [API and event conventions](docs/api/conventions.md)
- [Security baseline](docs/security/security-baseline.md)
- [Decision records](docs/decisions/README.md)
- [Contribution guide](CONTRIBUTING.md)

## License

No license has been selected yet. Until the project owners add one, do not
assume permission to redistribute the repository outside the team.
