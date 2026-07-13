# Getting started

## Current state

The repository currently contains architecture, collaboration guidance, empty
component boundaries, and validated version 1 consent/scoring contracts. There
is no application to start yet. Add real run commands to this document only when
the corresponding bootstrap tooling is merged and verified.

## Prerequisites for repository work

- Git 2.40 or newer
- Python 3.12 or newer for contract validation
- A Git hosting account with access to the repository
- A text editor that respects `.editorconfig`

Planned implementation work will also require Docker with Compose, Python 3.12,
Node.js, and Flutter. Pin exact versions in version files when each component is
bootstrapped; do not rely on “latest”.

## Prepare a checkout

```bash
git clone <repository-url> crux
cd crux
cp .env.example .env
git status
```

The copied `.env` is local and ignored by Git. Empty secret values are expected
until a component needs them. External integrations must remain in `mock` or
sandbox mode for local development.

Validate the shared contracts:

```bash
python -m venv .venv
.venv/bin/python -m pip install -r tests/contract/requirements.txt
.venv/bin/python scripts/validate_contracts.py
```

## Choose a workstream

1. Read the [MVP scope](../product/mvp-scope.md).
2. Pick a component in the
   [repository ownership map](../architecture/repository-boundaries.md).
3. Claim an issue and confirm that nobody else is editing the same shared files.
4. If multiple components are involved, land the contract first.
5. Create a short-lived branch using the
   [Git workflow](git-workflow.md).

## Bootstrap expectations for a new component

The first PR for an app or service should include:

- a component README with its purpose, owner, dependencies, and exact run/test
  commands;
- a pinned language/runtime version and component-owned dependency manifest;
- a minimal health check or start screen;
- one unit or component test proving the bootstrap works;
- lint and format configuration integrated with CI;
- an `.env` section containing names and safe local defaults only;
- a container definition for deployable services; and
- updates to the root documentation if the real commands differ from the plan.

Do not bootstrap every component in one pull request. Independent component PRs
reduce review size and lockfile conflicts.

## Local data rules

- Use only generated or explicitly approved synthetic fixtures.
- Do not copy production, bank, Aadhaar, PAN, GST, or Account Aggregator records
  into a local environment.
- Keep runtime data in ignored directories or disposable volumes.
- Never commit `.env`, provider responses, model input dumps, private keys, or
  signed user credentials.

## Troubleshooting

When a documented command eventually fails, record the exact command, operating
system, tool versions, and error. Fix the command and this document in the same
PR rather than maintaining setup instructions in chat.
