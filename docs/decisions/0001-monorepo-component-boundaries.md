# ADR 0001: Component-owned monorepo with contract boundaries

- Status: Accepted
- Date: 2026-07-13
- Owners: Project technical lead and component leads

## Context

Crux includes two clients, several backend capabilities, ML training and
inference, shared wire contracts, and deployment infrastructure. A small team
needs to work in parallel during a short build without hiding integration until
the end.

Separate repositories would reduce some file-level conflicts but would add
version coordination, access management, cross-repository CI, and local setup
cost before the product has stable boundaries. An unstructured monorepo would be
simple initially but would encourage cross-service imports and shared-file
contention.

## Decision

Use one monorepo with explicit component ownership under `apps/`, `services/`,
`ml/`, and `infra/`.

- Cross-component HTTP, event, and data shapes live in `contracts/`.
- Apps and services use contracts, not another component's implementation code.
- Stable, genuinely reusable libraries may live in `packages/` with a named
  maintainer; domain logic remains in its owning component.
- Component dependencies, tests, migrations, and documentation remain local
  where tooling permits.
- Shared contract changes merge before parallel provider and consumer changes.
- Cross-component verification lives in `tests/`.

## Consequences

### Positive

- One clone contains the complete demo and its documentation.
- Component teams usually edit separate directories.
- Contract diffs and cross-component impact are visible in one pull request.
- CI can validate the full flow while still targeting changed components.
- Refactoring a boundary does not require synchronized repository access changes.

### Costs and risks

- Root config, CI, contracts, and workspace lockfiles can become conflict
  hotspots and need assigned owners.
- The repository does not technically prevent a contributor from importing a
  service's internals; linting and review must enforce the rule.
- Broad CI can become slow unless it later uses change detection and caching.
- Too many tiny services can create deployment overhead, so logical boundaries
  may initially share one Compose stack and one physical database.

## Alternatives considered

### Repository per service

Rejected for the MVP because release coordination and developer setup would cost
more than the current team benefits from independent repositories.

### Monolith with internal modules

Not selected as the target because agent scaling and domain ownership are key to
the planned design. The MVP may deploy a subset together, but contracts remain
explicit so deployment can separate later.

### Shared integration branch

Rejected because it defers conflicts and creates a second source of truth.
Short-lived branches integrate through protected `main` instead.
