# Cross-component tests

Component unit and integration tests stay with the owning app or service. This
directory contains only tests that deliberately cross ownership boundaries.

```text
tests/
├── contract/    # providers and consumers against versioned wire contracts
├── e2e/         # a small number of complete user/system journeys
└── fixtures/    # synthetic shared test scenarios
```

Cross-component tests must use published interfaces and deterministic synthetic
fixtures. They must not reach into component internals or depend on real external
providers.
