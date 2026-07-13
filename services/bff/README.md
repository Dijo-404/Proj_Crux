# Backend for frontends (BFF)

Owns the planned FastAPI interface used by mobile and dashboard clients. It
aggregates service responses into client-oriented resources and submits
asynchronous commands; it does not own scoring models or bypass domain services.

- **Owner:** backend/API lead
- **Depends on:** auth, consent, scoring job, report, and credential contracts
- **Data:** owns no copy of domain data beyond bounded cache/job references
