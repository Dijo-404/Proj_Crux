# Report service

Owns generation of human-readable score reports and storage through an
S3-compatible object interface. Reports are secondary views of versioned score
facts, not independent sources of truth.

- **Owner:** reporting lead
- **Output:** expiring access reference and integrity metadata
- **Security:** escape content and prohibit untrusted remote resources in render
