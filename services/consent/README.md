# Consent service

Owns consent artifacts and their purpose, scope, grant, expiry, revocation, and
terms/policy version. It authorizes integration work against an active consent
reference.

- **Owner:** consent lead
- **Data schema:** planned `consent` schema
- **Invariant:** revoked or expired consent cannot authorize new collection
