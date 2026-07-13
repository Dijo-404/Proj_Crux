# Auth service

Owns identity, authentication, access/refresh token lifecycle, and role
assignments. Resource authorization remains the responsibility of the service
that owns the resource.

- **Owner:** identity lead
- **Data schema:** planned `auth` schema
- **Security:** signing keys and refresh-token material never enter Git or logs
