# Local Compose stack

Reserved for the repeatable local/demo stack. The first implementation should
start PostgreSQL with required extensions, Redis, NATS, MinIO, gateway, and only
the services needed by the first vertical slice. It must include health checks,
named disposable volumes, safe local credentials, and verified cleanup commands.
