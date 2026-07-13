# API and event conventions

This is the default contract for new Crux interfaces. Component-specific OpenAPI
and event schemas belong under `contracts/`; implementation details belong with
the providing service.

## HTTP APIs

### Paths and methods

- Prefix externally consumed endpoints with `/v1`.
- Use plural resource nouns: `/v1/scores`, `/v1/consents`.
- Use `GET` for safe reads, `POST` for creation or commands, `PATCH` for partial
  updates, and `DELETE` only when deletion is the domain action.
- Do not put verbs in resource paths unless the operation is a command that
  cannot be represented as a resource, such as credential verification.
- Use UTC RFC 3339 timestamps and opaque string identifiers at the wire boundary.

### Standard headers

| Header                      | Direction | Purpose                                         |
| --------------------------- | --------- | ----------------------------------------------- |
| `Authorization: Bearer ...` | Request   | Authenticated identity                          |
| `X-Request-ID`              | Both      | End-to-end diagnostic correlation               |
| `Idempotency-Key`           | Request   | Deduplicate retried commands                    |
| `Traceparent`               | Both      | W3C distributed tracing context                 |
| `Location`                  | Response  | URI of a created or accepted operation resource |

The gateway may create `X-Request-ID` when a trusted client does not provide one.
Never use a header supplied by an untrusted client as authorization evidence.

### Success responses

- `200 OK` for successful reads and commands with an immediate response.
- `201 Created` when a resource is created synchronously; include `Location`.
- `202 Accepted` for score computation and other asynchronous work; return the
  accepted operation resource and `Location`.
- `204 No Content` for successful operations with no response body.

Abridged asynchronous response; the
[canonical full fixture](../../contracts/examples/http/score-computation.queued.response.json)
defines every required field:

```json
{
  "id": "cmp_01J...",
  "status": "queued",
  "submitted_at": "2026-07-13T12:00:00Z",
  "links": {
    "self": "/v1/score-computations/cmp_01J...",
    "score": null
  }
}
```

Computation states are `queued`, `running`, `succeeded`, `failed`, and
`cancelled`. Terminal failures include a stable reason code and a safe
user-facing message.

### Errors

Use `application/problem+json` following RFC 9457. Do not leak stack traces,
provider payloads, model features, SQL, tokens, or personal data.

```json
{
  "type": "about:blank",
  "title": "Consent has expired",
  "status": 409,
  "code": "CONSENT_EXPIRED",
  "detail": "Renew consent before requesting a new score.",
  "request_id": "req_01J..."
}
```

`code` is a stable machine-readable identifier. `detail` may change and must not
be parsed by clients. Clients must display a safe fallback for unknown codes.

### Pagination and filtering

Use cursor pagination for growing collections:

```json
{
  "items": [],
  "next_cursor": "opaque-or-null"
}
```

Use a documented default and maximum page size. Cursors are opaque. Filters use
query parameters and must be allowlisted; never expose arbitrary database field
or sort expressions.

### Compatibility

Within `/v1`, providers may:

- add optional response fields;
- accept a new optional request field; and
- add a new endpoint or a new non-terminal event type.

Providers may not remove or rename fields, change field meaning or type, make an
optional request field required, or reuse an enum value with new semantics.
Breaking changes require `/v2` or a versioned event subject and an ADR.

Clients must ignore response fields they do not understand. Providers must use a
deprecation period and identify every known consumer before removal.

## Event contracts

Use NATS subjects with a version suffix:

```text
crux.<domain>.<event>.v1
```

Example: `crux.scoring.requested.v1`.

Every event uses a common envelope:

```json
{
  "event_id": "evt_01J...",
  "event_type": "scoring.requested",
  "event_version": 1,
  "occurred_at": "2026-07-13T12:00:00Z",
  "producer": "bff",
  "correlation_id": "req_01J...",
  "causation_id": null,
  "subject_id": "business_01J...",
  "data": {}
}
```

- Consumers must be idempotent by `event_id` or a documented business key.
- Consumers acknowledge only after durable processing.
- Retries use exponential backoff with a maximum attempt count.
- Exhausted messages go to a dead-letter subject with a safe reason code.
- Event payloads carry references and necessary facts, not raw source documents
  or secrets.
- Adding an optional field is compatible; changing meaning requires a new
  `event_version` and subject.

## Contract locations

```text
contracts/
├── openapi/       # one provider-owned OpenAPI document per public service
├── events/        # event envelope and domain event JSON schemas
├── json-schema/   # non-event cross-component schemas
└── examples/      # synthetic valid and invalid examples
```

Schema filenames should include a semantic name and major version, for example
`score-computation-v1.schema.json`. Contracts must have examples and validation
tests before consumers depend on them.

## Contract review checklist

- Is ownership and every known consumer named?
- Is the change backward compatible?
- Are identifiers, time zones, nullability, bounds, and units explicit?
- Are authorization, consent, and idempotency behaviors documented?
- Does the schema exclude unnecessary personal or financial data?
- Are success, failure, retry, and timeout behavior represented?
- Do synthetic examples and automated contract tests cover the change?
