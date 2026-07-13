# ADR 0002: Idempotent asynchronous score workflow

- Status: Accepted
- Date: 2026-07-13
- Owners: Backend and ML leads

## Context

A score may require provider retrieval, data normalization, several model calls,
explanation, fraud checks, and report or credential work. This duration is
variable and depends on external systems. Holding a client HTTP connection open
would create timeouts, duplicate submissions, and poor failure recovery.

## Decision

Score computation is an asynchronous job.

- `POST /v1/score-computations` requires an idempotency key and returns
  `202 Accepted`, a computation identifier, and the resource location to poll.
- NATS is the MVP event transport.
- The orchestrator runs financial, industry, and fraud tasks concurrently, then
  runs dependent explanation and permitted growth tasks.
- Job transitions are durable and monotonic; terminal states are `succeeded`,
  `failed`, or `cancelled`.
- Messages and side effects are idempotent. Retries must not create duplicate
  scores, reports, or credentials.
- Each result records input provenance, model version, correlation ID, and
  timestamps.
- Clients poll a job resource initially. Push notifications or WebSockets can be
  added without changing job semantics.

## Consequences

### Positive

- API latency is independent of model and provider latency.
- Agent work can scale and retry separately.
- Partial failure and queue delay become observable states.
- Duplicate client submissions can return the original job.

### Costs and risks

- The product must represent queued, running, failed, and stale states.
- Local development requires a message bus and worker processes.
- Exactly-once delivery is not assumed; every consumer needs deduplication.
- Workflow state, cancellation, timeout, retry, and dead-letter behavior require
  explicit tests.

## Alternatives considered

### Synchronous HTTP scoring

Rejected because the worst-case provider and inference path cannot fit a reliable
interactive timeout.

### Kafka for the MVP

Deferred. Kafka is appropriate for high-volume durable event streaming but adds
operational weight the initial demo does not need. An ADR can revisit transport
when measured scale or retention requirements justify it.

### Celery with Redis as the primary workflow

Not selected as the architecture default because the system already benefits
from domain events and a visible conditional graph. Redis remains useful for
cache and short-lived coordination.
