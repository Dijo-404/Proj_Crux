# Shared packages

Shared packages are deliberately limited. A package is justified when stable,
generic behavior is used by multiple components and has a named maintainer.
Domain logic remains in the service that owns the domain.

Planned package areas:

- `python/` for small Python utilities, observability helpers, or generated
  service clients;
- `typescript/` for generated clients or stable web-side utilities.

Do not share database models, service repositories, authorization shortcuts, or
mutable global configuration. Every package needs versioning, tests, a changelog
policy, and an explicit consumer list before code depends on it.
