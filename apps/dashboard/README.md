# Crux lender dashboard

Planned Next.js application for loan officers. Its first vertical slice covers a
business list, score detail, component/uncertainty view, benchmark, risk flags,
and credential verification.

- **Owner:** assign a web lead before implementation.
- **Consumes:** BFF OpenAPI contract; no direct database or agent access.
- **Security:** all authorization is rechecked by the backend; browser state must
  not contain unnecessary financial payloads.
- **Tests:** keep unit, component, accessibility, and browser tests here.

The bootstrap PR must add verified install, development, lint, type-check, test,
and build commands and pin Node and package-manager versions.
