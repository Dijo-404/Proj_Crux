# OpenAPI contracts

Store one source OpenAPI document per externally consumed provider. Prefer names
such as `bff-v1.yaml`. Generated clients and server code do not belong here; each
consumer owns its generated output and generation command.

Every document needs an owner, version, security schemes, stable error shape,
synthetic examples, and automated validation.
