# Architecture decision records

ADRs record durable technical decisions and their trade-offs. They prevent
important context from living only in chat, pull-request comments, or one
contributor's memory.

## Status values

- **Proposed:** under discussion; implementation must not depend on it yet.
- **Accepted:** current direction.
- **Superseded:** replaced by a later ADR, which must be linked.
- **Rejected:** considered and deliberately not selected.

## Index

| ADR                                           | Status   | Decision                                                     |
| --------------------------------------------- | -------- | ------------------------------------------------------------ |
| [0001](0001-monorepo-component-boundaries.md) | Accepted | Use a component-owned monorepo with contract boundaries      |
| [0002](0002-asynchronous-score-workflow.md)   | Accepted | Run score computation as an idempotent asynchronous workflow |

## Adding an ADR

Copy this shape into the next zero-padded file:

```markdown
# ADR NNNN: Short decision title

- Status: Proposed
- Date: YYYY-MM-DD
- Owners: Name or role

## Context

## Decision

## Consequences

## Alternatives considered
```

One ADR should answer one decision. Open it as `Proposed`, request review from
affected component owners, and mark it `Accepted` only when the decision is
agreed. Update the index in the same pull request.
