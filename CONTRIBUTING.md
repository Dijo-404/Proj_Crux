# Contributing to Crux

This guide is the team's working agreement for parallel development. The goal is
to make ownership clear, keep pull requests reviewable, and prevent shared files
from becoming routine merge-conflict hotspots.

## Before starting work

1. Create or claim an issue with a clear outcome and acceptance criteria.
2. Identify one primary component from the
   [ownership map](docs/architecture/repository-boundaries.md).
3. Comment on the issue if the change will touch a shared area: `contracts/`,
   `packages/`, `infra/`, `.github/`, a root configuration file, or a database
   contract consumed by another service.
4. Split broad work into a contract PR and one or more implementation PRs.
5. Branch from the latest `main`.

Do not use a long-lived branch per contributor. Branches represent changes, not
people.

## Branch names

Use lowercase kebab-case:

```text
<type>/<area>-<issue>-<short-description>
```

Examples:

```text
feat/financial-agent-42-score-endpoint
fix/dashboard-58-empty-risk-chart
docs/api-19-error-format
chore/infra-31-local-nats
```

Allowed types are `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, and
`security`.

## Keep branches current

```bash
git switch main
git pull --ff-only
git switch -c feat/component-123-short-description
```

Before opening or updating a pull request:

```bash
git fetch origin
git rebase origin/main
```

Resolve conflicts locally, run the relevant checks, and use
`git push --force-with-lease` only on your own feature branch. Never rewrite
`main` or another contributor's branch.

## Component boundaries

- Apps consume documented APIs or generated clients; they do not import service
  implementation code.
- Services do not import from other services. Shared code must earn a place in
  `packages/` and have a named maintainer.
- Each service owns its internal schema and migrations. Other services consume
  its API or events instead of querying its tables directly.
- Cross-service request and event shapes live in `contracts/`.
- ML training code lives in `ml/`; deployable inference wrappers live in the
  owning agent service.
- Cross-component scenarios belong in `tests/`; component tests stay with their
  component.

See [repository boundaries](docs/architecture/repository-boundaries.md) for the
full dependency rules.

## Contract-first changes

An API, event, or shared schema change affects more than one workstream. Use this
sequence:

1. Propose the contract and examples in a small PR under `contracts/`.
2. Identify consumers and compatibility impact in the PR description.
3. Merge a backward-compatible contract before consumer implementations branch.
4. Update providers and consumers in their own component PRs.
5. Remove deprecated fields only after all consumers have migrated.

Breaking changes require a new API or event version and an architecture decision
record (ADR). Do not coordinate breaking changes only through chat.

## High-conflict files

Coordinate before editing any of these:

- dependency lockfiles;
- root tool configuration and CI workflows;
- shared schemas and generated client configuration;
- local Compose manifests and shared environment examples;
- database bootstrap or migration ordering;
- common UI tokens or common Python/TypeScript packages.

If a feature requires one of these files, keep the edit minimal and call it out
in the pull request. Never reformat an unrelated shared file in the same PR.

## Commits

Write imperative, scoped commit messages. Conventional Commit prefixes are
recommended:

```text
feat(financial-agent): expose asynchronous score request
fix(dashboard): handle a score with no benchmark
docs(api): define the event envelope
```

Do not mix formatting, dependency upgrades, generated artifacts, and product
behavior in one commit unless they are inseparable.

## Pull requests

Before requesting review:

- keep the PR focused on one outcome;
- complete the PR template;
- add or update tests for changed behavior;
- update contracts and docs when behavior changes;
- include migration and rollback notes when data changes;
- confirm that no secrets, raw financial records, or personal data were added;
- rebase on `main` and run the relevant checks; and
- request review from the owner of each affected component.

Draft PRs are encouraged for early contract and architecture feedback. A draft is
not an integration branch: other work should depend on merged contracts, not on
an unreviewed feature branch.

## Review and merge policy

Recommended repository settings:

- protect `main` from direct pushes and force pushes;
- require at least one approval, and two for security, contracts, or migrations;
- dismiss stale approvals when new commits are pushed;
- require CI and resolved review threads;
- require conversation resolution; and
- squash merge feature branches, then delete them.

These controls must be enabled in the Git hosting settings; files in this
repository cannot enforce them by themselves.

## When a conflict happens

1. Rebase on the latest `origin/main`.
2. Ask the file owner about intent if both sides changed behavior.
3. Preserve both requirements; do not select a side solely to finish the rebase.
4. Re-run tests and inspect generated files after resolving.
5. Tell reviewers which conflicts were resolved and how.

## Definition of done

A change is ready only when it meets the
[project definition of done](docs/development/definition-of-done.md). Security
issues should follow [SECURITY.md](SECURITY.md), not a public bug issue.
