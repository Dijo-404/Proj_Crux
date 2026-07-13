# Definition of done

A change is done when another contributor can understand, verify, operate, and
change it safely. Not every checkbox applies to a documentation-only change, but
every applicable item must be satisfied or explicitly deferred in the PR.

## Scope and review

- The linked issue's acceptance criteria are met.
- The change stays within its stated component and non-goals.
- Owners of contracts, security-sensitive code, migrations, and shared files
  reviewed the relevant changes.
- The branch is rebased on `main` and contains no unexplained generated changes.

## Behavior and contracts

- Public behavior is represented by a reviewed API, event, or UI contract.
- Compatibility impact and affected consumers are documented.
- Commands and events are idempotent where retries are possible.
- Failure, timeout, empty, and partial-data behavior is defined.
- User-facing explanations distinguish facts, model estimates, and uncertainty.

## Quality

- Unit or component tests cover new logic and meaningful failure paths.
- Contract tests cover changed wire formats.
- Relevant integration or end-to-end scenarios pass using synthetic data.
- Formatting, linting, type checks, tests, and build checks pass.
- No disabled test or warning is introduced without a linked follow-up issue.

## Data and security

- Data collection is limited to a documented purpose and active consent.
- Authorization is enforced server-side for every protected resource.
- Secrets and sensitive values are absent from code, fixtures, logs, screenshots,
  and errors.
- New stored data has retention, deletion, encryption, and ownership decisions.
- Dependency or container risks are reviewed at the level appropriate to the
  change.
- Security-sensitive code has misuse and negative-path tests.

## ML-specific criteria

- Training data source, license/permission, and preprocessing are documented.
- Evaluation compares against a baseline and includes relevant subgroup checks.
- The model artifact is versioned outside normal Git when large, with an
  integrity digest and model card.
- Inference records the model version and handles missing data explicitly.
- Explanations are tested against machine-readable factors; an LLM cannot invent
  or change score drivers.

## Operations and documentation

- Structured logs, metrics, and trace context cover the important path without
  exposing sensitive data.
- Database changes include forward migration, rollback/mitigation notes, and a
  test on a representative synthetic dataset.
- Configuration names and safe defaults are documented in `.env.example`.
- Component README and focused docs contain verified run, test, and recovery
  instructions.
- Known limitations and follow-up work are linked, not hidden in comments or
  team chat.
