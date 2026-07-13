# Model card: financial-health reference v0.1.0

## Status

Transparent deterministic reference scorer for engineering integration and
guardrail testing. It is not a trained model, not validated on real MSME outcomes,
and not suitable for lending approval, denial, pricing, or underwriting.

## Intended use

- Exercise the financial-agent API, orchestration, and score mapping.
- Establish reproducible feature, missingness, uncertainty, and output invariants.
- Provide a baseline that a future trained candidate must outperform.
- Support synthetic demos clearly labeled as estimates.

## Inputs

Eight allowlisted, normalized aggregate features with explicit bounds:

- liquidity and cash-flow coverage ratios;
- cash-flow volatility and normalized revenue trend;
- EMI burden and bounced-payment ratios;
- GST on-time ratio; and
- account-history months.

The service rejects unknown fields and does not accept names, PAN, Aadhaar,
GSTIN, account numbers, transaction rows, addresses, geography, caste, gender,
language, or provider credentials.

## Method

Each feature is mapped through a documented monotonic transform. Four component
scores use fixed weights. Missing values shrink a component toward a neutral
prior of 50, and reduced feature/source coverage widens the reported interval.

This is not a Bayesian network or empirical-Bayes model. The method identifier is
`prior_shrinkage_reference_v1` to avoid overstating what it does.

## Guardrails

- Active, business-bound, purpose-bound, recently verified consent is required.
- Required source scopes, timestamps, observation windows, and freshness are
  checked before scoring.
- Feature snapshot digest, schema version, numeric ranges, and minimum coverage
  are enforced.
- Output numbers must be finite and ordered within 0–100.
- Exactly four unique components are required and weights must sum to one.
- Health band, validity, model version, artifact digest, and advisory-only use are
  enforced before returning a result.
- Logs and metrics exclude business, consent, feature, and score values.

## Evaluation

The checked-in release harness covers complete strong/stressed cases, supported
sparse data, insufficient coverage, expired consent, stale data, strict numeric
parsing, deterministic replay, interval width, model-manifest integrity, and a
warm in-process latency budget.

Passing these synthetic scenarios demonstrates implementation consistency only.
It does not establish accuracy, calibration, fairness, or real-world validity.

## Known limitations

- No learned relationship or outcome labels.
- No calibrated probability or validated confidence interval coverage.
- No cohort, temporal, subgroup, proxy, or real-world drift evaluation.
- Direct normalized-feature payloads are an MVP boundary; production should use
  an authenticated snapshot source with ownership verification and re-check
  consent before result persistence/publication.
- Consent revocation during the short synchronous call must ultimately be handled
  by an orchestrator-side second check before publishing the final score.

## Promotion requirements

A trained replacement requires approved data provenance, temporal holdout,
baseline comparison, missingness evaluation, calibration/coverage gates,
subgroup and proxy analysis with minimum cohort sizes, safe artifact format and
digest verification, reproducible training, and human approval. Synthetic labels
alone cannot justify production lending use.
