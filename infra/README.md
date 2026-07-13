# Infrastructure

Infrastructure configuration is separated by deployment concern:

```text
infra/
├── compose/        # shared local/demo stack
├── k8s/            # later deployment manifests or Helm configuration
├── terraform/      # later cloud resources
└── observability/  # metrics, dashboards, logs, and tracing configuration
```

The MVP starts with Docker Compose. Kubernetes and Terraform remain placeholders
until a real deployment requirement exists. Do not duplicate environment values
across layers; document the source of truth and keep secrets outside Git.

Changes to local Compose affect every developer and should be made in small,
dedicated PRs with startup, health-check, shutdown, and cleanup instructions.
