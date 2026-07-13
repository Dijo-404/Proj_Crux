# Event contracts

Versioned JSON Schema contracts for NATS domain events. Consumers must validate
compatible examples and remain idempotent under repeated delivery.

## Subject registry

| NATS subject                | Schema                             | Producer        | Primary consumers               |
| --------------------------- | ---------------------------------- | --------------- | ------------------------------- |
| `crux.scoring.requested.v1` | `scoring-requested-v1.schema.json` | BFF             | Orchestrator                    |
| `crux.scoring.completed.v1` | `scoring-completed-v1.schema.json` | Orchestrator    | BFF, credential/report services |
| `crux.scoring.failed.v1`    | `scoring-failed-v1.schema.json`    | Orchestrator    | BFF, operations                 |
| `crux.consent.revoked.v1`   | `consent-revoked-v1.schema.json`   | Consent service | Integration, BFF, orchestrator  |

All schemas compose `common-envelope-v1.schema.json`. A new optional field can be
added compatibly when consumers ignore unknown fields at deserialization, but
renaming, removal, type changes, or meaning changes require a new event version
and subject.

Events carry identifiers and necessary facts, never raw financial documents,
provider credentials, or unrestricted model features.
