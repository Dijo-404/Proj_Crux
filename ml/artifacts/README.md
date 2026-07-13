# Model artifact metadata

Commit small, reviewable manifests and model cards here; never commit large model
binaries. The repository ignores common model formats. Approved production
artifacts belong in a restricted artifact store and must be loaded only after
verifying their immutable digest and safe format.

Each version directory must contain:

- `manifest.json` with model/version/schema/policy identifiers, artifact type,
  immutable digest, implementation or artifact reference, and evaluation suite;
- `model-card.md` covering status, intended and prohibited uses, input data,
  method, guardrails, evaluation evidence, limitations, and promotion gates.

`financial-health-reference-v0.1.0/` describes a deterministic code
specification, not a trained model artifact. Its digest is recomputed by the
release harness so changes to scoring rules require an explicit versioned
manifest update.
