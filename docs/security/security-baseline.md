# Security and data-handling baseline

Crux is designed around financial and identity-related data. This baseline
applies to prototypes, tests, demos, and production work. It is engineering
guidance, not a substitute for legal review of DPDP, RBI, Account Aggregator, or
provider obligations.

## Core principles

- Collect the minimum data required for a named product purpose.
- Verify active, unrevoked consent before collection and each reuse.
- Deny access by default and authorize at the business-resource boundary.
- Keep raw provider data for the shortest feasible period.
- Use synthetic data in development, tests, screenshots, and demos.
- Make score inputs, model version, uncertainty, and issuance events auditable.
- Never let natural-language generation alter a score or its factual drivers.

## Data classification

| Class        | Examples                                                                   | Handling                                                        |
| ------------ | -------------------------------------------------------------------------- | --------------------------------------------------------------- |
| Restricted   | Aadhaar data/tokens, PAN, bank transactions, private keys, provider tokens | Field encryption, strict allowlist, no logs, shortest retention |
| Confidential | GST returns, loans, score features, fraud flags, consent artifacts         | Encryption, scoped access, redacted logs, audited use           |
| Internal     | Synthetic fixtures, system topology, non-secret configuration              | Team access, repository rules                                   |
| Public       | Approved product docs and published API descriptions                       | Explicit approval before publication                            |

Never store a raw Aadhaar number. Prefer a provider-issued reference, token, or
verification result. Display and log only masked identifiers when a workflow
genuinely requires recognition.

## Authentication and authorization

- Use short-lived access tokens and rotated refresh tokens.
- Validate issuer, audience, signature, expiry, and not-before claims.
- Perform authorization in the service that owns the resource; gateway
  authentication alone is insufficient.
- Bind business access to explicit roles and relationships.
- Require step-up authentication for consent changes, credential issuance,
  exports, and other high-impact actions.
- Record administrative actions in a tamper-evident, append-only audit stream.

## Consent and purpose limitation

A consent record includes the data principal, fiduciary/provider, purpose,
scope, grant time, expiry, revocation, and the policy or terms version shown to
the user.

Every ingestion or score job carries a consent reference. A revoked or expired
consent prevents new collection and processing unless a documented legal basis
applies. Revocation must also trigger the product's documented retention and
deletion behavior.

## Cryptography and secrets

- Use TLS for all network traffic, including service-to-service communication in
  non-local environments.
- Use managed KMS/Vault-style envelope encryption for restricted fields.
- Keep signing and encryption keys out of source, container images, logs, and
  general environment documentation.
- Separate credential-signing keys from application JWT keys.
- Publish only public verification material in a DID document.
- Rotate keys and document how old credentials or tokens are verified or
  revoked.
- Keep local development keys disposable and visibly non-production.

Do not invent custom cryptographic formats. Credential format, canonicalization,
expiry, revocation, and verifier behavior require a reviewed ADR and test vectors
before release.

## API and event security

- Validate payload type, size, bounds, and allowlisted enum values at ingress.
- Use idempotency keys for retried financial commands.
- Apply rate limits by identity and risk, not IP address alone.
- Set timeouts and response-size limits on provider calls.
- Protect against server-side request forgery in document/provider URL handling.
- Put references in events instead of raw documents or full financial payloads.
- Authenticate publishers and authorize subject-level NATS permissions.
- Use safe, stable error codes; keep internal details in restricted diagnostics.

## Application security

- Mobile secrets are never assumed to be confidential; enforce trust server-side.
- Use secure platform storage for refresh tokens and clear it at logout/revocation.
- The web dashboard uses secure, `HttpOnly`, `SameSite` cookies where applicable,
  CSRF protection, and a restrictive content security policy.
- Reports escape untrusted content and prohibit remote resource loading during
  rendering.
- File uploads are allowlisted by type and size, stored outside web roots, and
  scanned before further processing.

## ML and explanation safety

- Track training-data provenance, allowed use, preprocessing, and artifact hash.
- Evaluate missingness, calibration, drift, and relevant subgroup performance.
- Treat model and vector-store inputs as sensitive financial data.
- Construct explanations from approved machine-readable factors. An LLM may
  rewrite those facts for readability but may not add unsupported reasons,
  recommendations, or guarantees.
- Separate fraud observations from final adjudication and support human review.
- Never present the health score as guaranteed credit approval.

## Logging and audit

Use an allowlist for log fields. Safe examples include request ID, component,
operation, duration, status category, model version, and redacted resource ID.

Never log:

- authorization headers, cookies, provider tokens, or keys;
- raw PAN, Aadhaar, bank account, GST return, or transaction data;
- full request/response bodies from financial providers;
- model prompts containing user financial facts; or
- signed credentials and private claims.

Audit events and operational logs serve different purposes. Audit events record
who performed a sensitive action on which resource and under what authority;
they should not contain the sensitive resource payload.

## Pull-request security checklist

- What new data enters, leaves, or persists?
- Which consent and authorization checks protect it?
- Could it appear in logs, traces, metrics, errors, screenshots, or fixtures?
- What happens after consent expiry, revocation, account deletion, or a retry?
- Are secrets managed and rotated outside the repository?
- Are abuse, negative, and provider-failure paths tested?
- Is a threat-model update needed for the changed trust boundary?

Use [SECURITY.md](../../SECURITY.md) for private vulnerability reporting.
