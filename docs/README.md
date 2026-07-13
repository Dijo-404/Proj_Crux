# Crux documentation

This directory separates current working agreements from the original technical
exploration. If documents disagree, accepted ADRs and the focused documents
below take precedence over alternatives in `initial-doc.md`.

## Read by role

### Everyone

1. [Project README](../README.md)
2. [MVP scope](product/mvp-scope.md)
3. [Repository boundaries](architecture/repository-boundaries.md)
4. [Git workflow](development/git-workflow.md)
5. [Definition of done](development/definition-of-done.md)

### App and service developers

- [System overview](architecture/system-overview.md)
- [BFF OpenAPI v1](../contracts/openapi/bff-v1.yaml)
- [API and event conventions](api/conventions.md)
- [Local setup](development/getting-started.md)
- [Security baseline](security/security-baseline.md)

### Architecture and technical leads

- [Architecture decision records](decisions/README.md)
- [Original technical draft](initial-doc.md)

## Documentation map

| Directory       | Purpose                                            |
| --------------- | -------------------------------------------------- |
| `api/`          | HTTP, event, compatibility, and contract rules     |
| `architecture/` | System shape and dependency boundaries             |
| `decisions/`    | Accepted or proposed architecture decisions        |
| `development/`  | Setup, branching, reviews, and completion criteria |
| `product/`      | MVP outcome, scope, users, and exclusions          |
| `security/`     | Data handling and implementation security baseline |

## Updating documentation

- Update the nearest focused document in the same PR as behavior.
- Add an ADR for a durable choice that changes component boundaries, data
  ownership, integration style, or a major technology.
- Keep commands executable and mark planned commands or components clearly.
- Use relative links inside `docs/` so forks and branches remain navigable.
- Do not duplicate a rule across documents unless one location is explicitly a
  summary that links to the canonical version.

The [original draft](initial-doc.md) records the broad vision and alternatives.
Do not silently rewrite its history when a decision changes; record the final
choice in an ADR and update the current architecture documents.
