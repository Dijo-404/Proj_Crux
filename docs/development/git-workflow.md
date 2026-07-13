# Git workflow for parallel development

This workflow uses a protected `main` branch and short-lived feature branches.
It avoids a permanent `develop` or shared integration branch because those
branches delay integration and collect conflicts.

## Normal change flow

```mermaid
flowchart LR
    Issue[Claim scoped issue] --> Update[Update local main]
    Update --> Branch[Create component branch]
    Branch --> Commit[Small tested commits]
    Commit --> Rebase[Rebase on origin/main]
    Rebase --> PR[Open pull request]
    PR --> Checks[Review and CI]
    Checks --> Squash[Squash merge]
    Squash --> Delete[Delete branch]
```

### 1. Claim and scope the work

The issue must name the primary component, acceptance criteria, non-goals, and
shared files. Two branches should not implement the same contract or edit the
same migration.

### 2. Create a branch from current `main`

```bash
git switch main
git pull --ff-only
git switch -c feat/financial-agent-42-score-endpoint
```

Use the naming rules in [CONTRIBUTING.md](../../CONTRIBUTING.md).

### 3. Commit in the owning directory

Keep the majority of a branch inside one component. If implementation reveals a
contract change, pause the consumer work and propose the contract separately.
Do not use a feature branch as an unofficial shared dependency.

### 4. Rebase before review

```bash
git fetch origin
git rebase origin/main
```

Use `git push --force-with-lease` only after rebasing your own remote branch.
Never use plain `--force`.

### 5. Open a focused pull request

Complete the template, link the issue, identify affected owners, and include the
actual validation commands and results. Open a draft early when a contract,
migration, or security decision needs input.

### 6. Squash merge

After required checks and approvals pass, squash merge into `main` and delete the
branch. Pull the new `main` before starting the next issue.

## Parallel feature sequence

When dashboard, mobile, and backend contributors need the same endpoint:

1. The API steward merges an OpenAPI contract plus synthetic examples.
2. App contributors build against a generated or mock client from that merged
   contract in separate branches.
3. The service owner implements the provider contract in another branch.
4. Contract tests verify the provider and client assumptions.
5. End-to-end wiring lands after both sides are independently reviewable.

This sequence creates a stable shared boundary before parallel implementation.

## Choosing branch scope

Good branch scopes:

- one mobile screen using an existing API;
- one service endpoint and its tests;
- one versioned event plus examples;
- one Terraform module with no product behavior; or
- one documentation decision.

Split a branch when it changes unrelated components, upgrades shared tooling,
performs broad formatting, and adds product behavior at the same time.

## Conflict-prone work

| Change               | Coordination rule                                                     |
| -------------------- | --------------------------------------------------------------------- |
| API/event schema     | Merge contract first; notify every consumer                           |
| Dependency upgrade   | Dedicated PR owned by component maintainer                            |
| Shared lockfile      | Only one open lockfile-changing PR at a time                          |
| Database migration   | Service owner assigns the next migration; never renumber merged files |
| Root config or CI    | Small dedicated PR reviewed by platform owner                         |
| Generated code       | Regenerate from merged input; do not hand-merge generated output      |
| Repo-wide formatting | Schedule when long-lived branches are closed                          |

## Urgent fixes

Branch a hotfix from `main`, keep it limited to the production issue, and follow
the same review and checks. After merge, active feature branches rebase on
`main`. Do not patch only a deployment branch and forget the source branch.

## Recommended hosting settings

Protect `main`, block force pushes and deletion, require current reviews and CI,
and enable squash merge. Once real team handles are known, add CODEOWNERS by
component. These are repository-host settings and must be configured separately.

For contract pull requests, require the `Contract validation` status check.
