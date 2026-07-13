# System overview

## Status and intent

This document describes the planned Crux MVP architecture. No runtime components
exist in the repository yet. Choices marked **MVP default** narrow the alternatives
in the original draft so contributors can implement compatible components.

Crux produces a financial-health assessment for an MSME from consented financial
signals. The output includes component scores, uncertainty, explanations, risk
signals, and an optional signed credential. Scoring is asynchronous because data
collection and model inference should not block an HTTP request.

## System context

```mermaid
flowchart TB
    Owner[MSME owner] --> Mobile[Mobile application]
    Officer[Loan officer] --> Dashboard[Lender dashboard]
    Mobile --> Crux[Crux platform]
    Dashboard --> Crux
    Crux --> AA[Account Aggregator sandbox]
    Crux --> GST[GST verification sandbox]
    Crux --> KYC[eKYC sandbox]
    Crux --> LLM[Hosted language model]
    Crux --> Bank[Credential verifier / lender]
```

External providers must be accessed through adapters. Local development and
automated tests use mock implementations with synthetic data.

## Component model

```mermaid
flowchart LR
    subgraph Clients
      Mobile[Flutter mobile]
      Dashboard[Next.js dashboard]
    end
    subgraph Edge
      Gateway[Traefik gateway]
      BFF[FastAPI BFF]
    end
    subgraph Workflow
      Bus[NATS]
      Orchestrator[LangGraph orchestrator]
    end
    subgraph Agents
      Financial[Financial agent]
      Industry[Industry agent]
      Fraud[Fraud agent]
      Explain[Explainability agent]
      Growth[Growth agent]
    end
    subgraph Platform
      Auth[Auth]
      Consent[Consent]
      Integration[DPI integration]
      Credential[Credential service]
      Report[Report service]
    end
    subgraph Data
      Postgres[(PostgreSQL + TimescaleDB)]
      Redis[(Redis)]
      Objects[(MinIO / S3)]
    end

    Mobile --> Gateway
    Dashboard --> Gateway
    Gateway --> BFF
    BFF --> Auth
    BFF --> Consent
    BFF --> Bus
    Consent --> Integration
    Integration --> Bus
    Bus --> Orchestrator
    Orchestrator --> Financial
    Orchestrator --> Industry
    Orchestrator --> Fraud
    Financial --> Explain
    Industry --> Explain
    Fraud --> Explain
    Explain --> Growth
    Orchestrator --> Credential
    Orchestrator --> Report
    Financial --> Postgres
    Orchestrator --> Redis
    Report --> Objects
```

The diagram shows logical ownership. The MVP may run several services in one
local Compose stack and one physical PostgreSQL instance while retaining service
boundaries in code and database schemas.

## Score computation flow

1. A client creates or refreshes consent through the BFF.
2. The integration service retrieves provider data only within active consent.
3. The client submits `POST /v1/score-computations` with an idempotency key.
4. The API returns `202 Accepted` and a computation resource to poll.
5. The orchestrator runs financial, industry, and fraud work in parallel.
6. The explainability agent consumes those results and produces machine-readable
   factors before any natural-language rendering.
7. The growth agent runs only when fraud and policy rules allow it.
8. The final score, model version, uncertainty, and provenance are stored.
9. The client polls a job resource or receives a later push notification.
10. On request, the credential service issues an expiring signed credential and
    the report service creates a human-readable report.

Every transition must be retry-safe. A repeated message may not create a second
score, consent record, report, or credential.

## MVP technology defaults

| Concern           | MVP default                                | Reason                                               |
| ----------------- | ------------------------------------------ | ---------------------------------------------------- |
| Mobile            | Flutter + Riverpod                         | One mobile codebase with explicit state boundaries   |
| Dashboard         | Next.js + TypeScript                       | Dense lender workflows and mature web tooling        |
| APIs              | Python 3.12 + FastAPI                      | Shared validation approach across services           |
| Workflow          | LangGraph                                  | The scoring process is a conditional directed graph  |
| Messaging         | NATS                                       | Smaller operational footprint than Kafka for the MVP |
| Primary data      | PostgreSQL 16                              | Transactional system of record                       |
| Time series       | TimescaleDB extension                      | Cash-flow aggregation inside PostgreSQL              |
| Vector search     | pgvector initially                         | Avoid a separate vector database in the MVP          |
| Cache / job state | Redis 7                                    | Short-lived coordination and cached lookups          |
| Object storage    | MinIO locally, S3-compatible in deployment | Portable report and document storage                 |
| Gateway           | Traefik                                    | Straightforward local container routing              |
| Local runtime     | Docker Compose                             | Fastest shared development and demo path             |

These defaults can change through an ADR. A contributor should not introduce a
listed alternative in one component without updating the decision record and
its operational impact.

## Data ownership

- Auth owns identities, sessions, and roles.
- Consent owns purpose, scope, grant, expiry, and revocation artifacts.
- Integration owns provider request state and normalized ingestion provenance;
  it does not become the system of record for a user's identity.
- Financial agent owns score inputs, model outputs, confidence values, and model
  version references.
- Fraud agent owns fraud observations and their resolution state.
- Credential service owns issuance and revocation status.
- Audit records are append-only and contain references, not raw sensitive
  payloads.

For the MVP, these domains can use separate PostgreSQL schemas in one instance.
Services must not read another domain's tables directly.

## Reliability and observability

- Carry a request or correlation ID from the gateway through messages and agent
  calls.
- Use structured logs with field allowlists; never log source documents, tokens,
  PAN, Aadhaar data, or full model feature vectors.
- Measure API latency, queue delay, agent duration, retry count, and terminal job
  outcomes.
- Add timeouts and bounded retries for every network call.
- Send exhausted asynchronous jobs to a dead-letter subject with a reason code.
- Store the model version and input provenance needed to reproduce a score.

## Related documents

- [Repository boundaries](repository-boundaries.md)
- [API and event conventions](../api/conventions.md)
- [Security baseline](../security/security-baseline.md)
- [ADR 0001: monorepo boundaries](../decisions/0001-monorepo-component-boundaries.md)
- [ADR 0002: asynchronous scoring](../decisions/0002-asynchronous-score-workflow.md)
