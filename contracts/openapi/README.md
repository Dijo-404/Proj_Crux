# OpenAPI contracts

`bff-v1.yaml` is the current client-facing source contract. Future externally
consumed providers get one source OpenAPI document per major version. Generated
clients and server code do not belong here; each consumer owns its generated
output and generation command.

Every document needs an owner, version, security schemes, stable error shape,
synthetic examples, and automated validation.
