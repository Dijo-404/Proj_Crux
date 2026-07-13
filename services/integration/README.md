# Integration service

Owns outbound adapters for Account Aggregator, GST, eKYC, OCEN, and ULI-style
providers. Provider-specific payloads are normalized at this boundary; other
services depend on Crux contracts, not a vendor SDK.

- **Owner:** integration lead
- **Local behavior:** mock adapters with synthetic fixtures by default
- **Security:** enforce timeouts, allowlisted destinations, redaction, and consent
