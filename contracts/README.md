# Cross-component contracts

This directory is the stable meeting point for parallel work. It contains wire
formats only, not service implementation or generated business logic.

```text
contracts/
├── openapi/       # provider-owned HTTP API descriptions
├── events/        # event envelopes and domain-event schemas
├── json-schema/   # other shared serialized structures
└── examples/      # synthetic valid and invalid payloads
```

A contract change names its provider, consumers, compatibility impact, and
version. Merge backward-compatible contracts before provider and consumer
branches begin. Follow [API and event conventions](../docs/api/conventions.md).
