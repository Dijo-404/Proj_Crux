# Contract changelog

All notable changes to cross-component wire contracts are recorded here. Contract
versions follow semantic versioning independently of application release
versions.

## Unreleased

No changes yet.

## 1.0.0 — 2026-07-13

Initial contract for the first vertical slice:

- create, inspect, revoke, and inspect revocation of purpose-bound consent;
- submit and poll an asynchronous score computation;
- retrieve one score or paginated business score history;
- standardized bearer authentication, idempotency, request correlation, cursor
  pagination, and RFC 9457 problem responses;
- version 1 events for scoring requested, completed, failed, and consent revoked;
- synthetic positive and negative examples with automated validation.

Known consumers are the mobile app, lender dashboard, BFF, consent service,
orchestrator, scoring agents, credential service, and report service.
