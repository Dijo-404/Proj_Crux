# Security policy

Crux handles planned financial and identity workflows. Treat security reports,
credentials, access tokens, and personal data as sensitive even during the
prototype stage.

## Reporting a vulnerability

Do not open a public issue containing exploit details, credentials, personal
data, or production endpoints. Contact the project owner privately through the
team's agreed security channel. The team must add a monitored security contact
before any public deployment.

Include a concise impact statement, reproduction steps using synthetic data, and
the affected commit or component. Do not access or modify real user data while
testing a report.

## Supported versions

There is no released version yet. Security fixes currently target the latest
commit on `main`.

The implementation baseline is documented in
[docs/security/security-baseline.md](docs/security/security-baseline.md).
