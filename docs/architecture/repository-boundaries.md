# Repository and ownership boundaries

The repository is organized so most contributors can change one component
without touching files owned by another workstream. Directory ownership should
be assigned to named team members once the team is formed.

## Ownership map

| Path                           | Suggested owner          | Owns                                        | Must coordinate with      |
| ------------------------------ | ------------------------ | ------------------------------------------- | ------------------------- |
| `apps/mobile/`                 | Mobile lead              | Flutter UX, local state, mobile tests       | API contract owners       |
| `apps/dashboard/`              | Web lead                 | Lender UX, web state, dashboard tests       | API contract owners       |
| `services/bff/`                | Backend/API lead         | Client-shaped APIs and aggregation          | Apps and service owners   |
| `services/auth/`               | Identity lead            | Authentication, sessions, RBAC hooks        | Security and BFF          |
| `services/consent/`            | Consent lead             | Consent lifecycle and policy checks         | Integration and security  |
| `services/integration/`        | Integrations lead        | AA, GST, eKYC, and ULI adapters             | Consent and contracts     |
| `services/orchestrator/`       | Workflow lead            | Score DAG, job state, retries               | All agent owners          |
| `services/*-agent/`            | Agent/model owner        | One bounded inference capability            | Orchestrator and ML       |
| `services/credential-service/` | Credential lead          | Issuance, verification, revocation          | Security and scoring      |
| `services/report-service/`     | Reporting lead           | PDF/report rendering and storage            | BFF and scoring           |
| `contracts/`                   | API steward              | Cross-component wire formats                | Every affected consumer   |
| `packages/`                    | Maintainer per package   | Narrow reusable code/generated clients      | Consumers of that package |
| `ml/`                          | ML lead                  | Training, evaluation, datasets, model cards | Agent owners              |
| `infra/`                       | Platform lead            | Local/runtime infrastructure                | All component owners      |
| `tests/`                       | Quality lead             | Cross-component verification                | Owners in the tested flow |
| `docs/`                        | Relevant component owner | Current decisions and operating guides      | Technical lead for ADRs   |

Replace suggested roles with real ownership in a hosting-platform `CODEOWNERS`
file after usernames or teams are known. Do not commit fake handles: an invalid
CODEOWNERS file gives a false sense that review is enforced.

## Dependency rules

```mermaid
flowchart TD
    Apps[apps] --> Contracts[contracts / generated clients]
    Apps --> BFF[services/bff]
    BFF --> Contracts
    BFF --> Services[domain services]
    Services --> Contracts
    Services --> Packages[small shared packages]
    Agents[agent services] --> ModelArtifacts[versioned model artifacts]
    ML[ml training and evaluation] --> ModelArtifacts
    Tests[cross-component tests] --> Apps
    Tests --> Services
    Infra[infra] --> Apps
    Infra --> Services
```

The arrows indicate allowed consumption, not source-code imports in every case.

1. No service imports another service's internal modules.
2. Apps do not read service databases or depend on service implementation code.
3. Cross-component data crosses a versioned HTTP or event contract.
4. Shared packages contain stable, generic behavior. They are not a shortcut for
   moving domain logic out of its owning service.
5. Training code never runs in an API request path. An agent loads a reviewed,
   versioned artifact and exposes bounded inference behavior.
6. Infrastructure can configure components but must not contain product logic.

## Planned component layout

Each app or service should converge on this internal shape when implementation
starts. Tool-specific names may vary, but responsibilities should remain clear.

```text
component/
├── README.md           # purpose, owner, run/test commands, dependencies
├── src/                # production source
├── tests/              # unit and component tests
├── migrations/         # only when the component owns persistent data
├── Dockerfile          # only for deployable components
└── pyproject.toml      # or package.json/pubspec.yaml, owned by this component
```

Prefer per-component dependency manifests and tests. If a workspace-level
lockfile is later adopted, the team must nominate an owner and serialize
dependency updates because the lockfile becomes a shared conflict point.

## Database boundaries

One PostgreSQL instance is sufficient for local development, but each bounded
domain owns a schema and its migration history. Use schema-qualified names and
APIs/events across domains.

- A migration is changed only by the owning service.
- Never edit a migration that has reached `main`; add a new migration.
- Avoid cross-schema foreign keys that prevent independent migration.
- Publish stable identifiers in contracts instead of sharing ORM models.
- Coordinate migration order in `infra/` only when deployment genuinely requires
  it.

## Changes that require an ADR

Create or update an ADR when a change:

- adds, removes, combines, or splits a service;
- changes which component owns data;
- introduces a shared runtime dependency or shared package used by three or more
  components;
- changes synchronous communication to events or the reverse;
- replaces a major technology default; or
- introduces a breaking public contract.

## Reducing merge conflicts in practice

- Assign an issue and component owner before a branch starts.
- Land shared contracts before parallel provider and consumer work.
- Keep generated clients out of a contract PR when generation creates large
  diffs; update each client in its implementation PR.
- Separate dependency upgrades from feature work.
- Avoid repository-wide formatting while active feature branches are open.
- Rebase short-lived branches daily when `main` is changing quickly.
- Use feature flags for incomplete integrations instead of a shared integration
  branch.

The canonical step-by-step workflow is in
[the Git workflow](../development/git-workflow.md).
