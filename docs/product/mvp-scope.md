# MVP scope

## Product outcome

An MSME owner can consent to the use of synthetic or sandbox financial data,
receive an explainable health score with uncertainty, inspect improvement
scenarios, and share a verifiable short-lived credential. A lender can inspect
the score, evidence summary, benchmark, risk signals, and credential validity.

The MVP demonstrates the complete trust and scoring flow; it is not a production
credit-decision engine.

## Primary users

### MSME owner

Needs a simple mobile experience, control over data consent, understandable score
drivers, and a portable result.

### Loan officer

Needs a dense dashboard view of score components, data freshness, uncertainty,
benchmarks, flags, provenance, and credential verification.

### Platform operator

Needs traceable jobs, safe retries, provider health, model versions, and an audit
trail without access to unnecessary personal data.

## In scope

- Mock or sandbox AA, GST, and eKYC adapters behind one integration interface.
- Explicit consent grant, expiry, and revocation lifecycle.
- Synthetic MSME dataset and reproducible feature preparation.
- Bayesian missing-data handling and a baseline gradient-boosted score.
- Component scores, confidence interval, model version, and data freshness.
- Industry comparison using a documented synthetic benchmark dataset.
- Basic anomaly/fraud indicators with clear non-adjudication language.
- Explanations grounded in machine-readable score factors.
- A bounded what-if simulator over supported features.
- Flutter mobile happy path and Next.js lender dashboard happy path.
- PDF summary and an expiring signed credential with verifier flow.
- Local Docker Compose deployment, contract tests, core end-to-end test, logs,
  metrics, and trace correlation.

## Out of scope for the MVP

- Real lending decisions, automated approval/denial, or production underwriting.
- Live storage of raw Aadhaar data or real customer bank/financial records.
- Production ULI integration when an appropriate sandbox is unavailable.
- Direct money movement, loan disbursement, or repayment collection.
- A custom blockchain, token, or distributed ledger.
- Self-hosted foundation-model training or a dedicated GPU platform.
- Multi-cloud Kubernetes production operations.
- Training on unapproved scraped or personally identifiable datasets.
- Claims of regulatory certification or legal compliance without review.

## Success criteria

1. A synthetic user grants scoped consent and starts a score job.
2. The API returns immediately and the job completes through the orchestrated
   agent flow.
3. Mobile and dashboard clients display the same versioned score, confidence,
   freshness, and factual drivers.
4. Missing input data produces explicit uncertainty rather than silent defaults.
5. A bounded input change produces a traceable what-if delta without retraining.
6. A credential verifies offline against published public material and rejects
   an altered, expired, or revoked credential.
7. Revoked consent prevents new provider retrieval and score computation.
8. The demo uses synthetic data and logs contain no restricted values.
9. One automated end-to-end scenario exercises consent, scoring, explanation,
   and credential verification.

## Workstreams

| Workstream            | Primary paths                                        | Initial deliverable                         |
| --------------------- | ---------------------------------------------------- | ------------------------------------------- |
| Mobile                | `apps/mobile/`                                       | Consent and score-result happy path         |
| Dashboard             | `apps/dashboard/`                                    | Lender score and risk detail view           |
| Platform APIs         | `services/bff/`, `auth/`, `consent/`, `integration/` | Identity, consent, and mock ingestion       |
| Scoring               | agent services and `ml/`                             | Versioned baseline score pipeline           |
| Trust and reporting   | credential/report services                           | Verifier and downloadable synthetic report  |
| Contracts and quality | `contracts/`, `tests/`                               | Wire contracts and cross-component scenario |
| Platform              | `infra/`, `.github/`                                 | Repeatable local stack and CI checks        |

Workstream leads should agree on contracts and synthetic examples before
parallel UI and service implementation starts.
