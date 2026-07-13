# Contract examples

Small synthetic payloads used by documentation and automated contract tests.

- `http/` contains valid BFF request and response payloads.
- `ml/` contains valid internal financial-agent payloads.
- `events/` contains valid NATS event payloads.
- `invalid/` contains payloads that must fail their declared schema.
- `manifest.yaml` maps every example to its schema and expected validity.

Examples must not contain copied provider responses, real identifiers, or
personal/financial records. Add every new JSON example to the manifest so the
contract validator can detect untested fixtures.
