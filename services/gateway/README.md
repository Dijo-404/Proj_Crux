# Gateway

Owns the planned Traefik edge configuration: routing, TLS termination, request
size limits, rate limits, and forwarding of trusted correlation headers. It does
not contain product logic or replace service-level authorization.

- **Owner:** platform lead
- **Depends on:** deployed route inventory and security policy
- **Contract:** public routes are described by provider OpenAPI documents
