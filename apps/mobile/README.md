# Crux mobile app

Planned Flutter application for MSME owners. Its first vertical slice covers
onboarding, consent status, asynchronous score progress, the score result, and a
bounded what-if view.

- **Owner:** assign a mobile lead before implementation.
- **Consumes:** BFF OpenAPI contract; no direct agent or database access.
- **Local data:** cache only the minimum needed for offline score viewing; store
  tokens using platform secure storage.
- **Tests:** keep widget, state, and app integration tests in this directory.

The bootstrap PR must replace this section with verified install, run, format,
analyze, and test commands and pin the Flutter version.
