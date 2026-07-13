# Crux - Technical Architecture and Scalable Tech Stack

Financial Health Score platform for MSMEs. Built for IDBI Innovate 2026, PS3.

> **Document status:** original architecture exploration. It intentionally keeps
> alternatives considered during planning. For current MVP defaults and team
> boundaries, use the [system overview](architecture/system-overview.md),
> [repository boundaries](architecture/repository-boundaries.md), and
> [decision records](decisions/README.md).

---

## 1. Design Principles

- Agent-based, not monolithic scoring. Each agent is an independently deployable service.
- Explainability is a first-class output, not a post-hoc layer. Every score carries SHAP values and natural language reasoning from generation.
- Bayesian core for missing/sparse data. MSME financial data is incomplete by default (informal cashflow, partial GST history). Point-estimate models (plain XGBoost) fail here without proper imputation. Bayesian networks handle uncertainty natively.
- Async by default. AI inference never blocks the request path. Every score computation is a job, not a synchronous call.
- Portable output. The score should not be a number trapped in your database. It should be a signed, verifiable artifact the MSME owns and can present to any lender.

---

## 2. High-Level Architecture

```
Client Layer (Flutter app + Next.js bank dashboard)
        |
API Gateway (Kong / Traefik) - auth, rate limit, routing
        |
BFF Layer (FastAPI) - aggregates for mobile/web views
        |
Message Bus (NATS or Kafka) - event-driven agent triggers
        |
Agent Orchestrator (LangGraph / CrewAI on FastAPI)
   |-- Financial Agent
   |-- Industry Benchmark Agent
   |-- Explainability Agent
   |-- Growth Advisor Agent
   |-- Fraud Agent
        |
ML Serving Layer (BentoML / Ray Serve / Triton)
        |
Data Layer (PostgreSQL + TimescaleDB, Redis, Qdrant, MinIO/S3)
        |
DPI Integration Layer (AA, OCEN, GST, ULI, eKYC)
```

Each agent is a separate FastAPI microservice with its own model artifacts. The orchestrator calls agents in parallel where possible (Financial + Industry + Fraud run concurrently), then feeds outputs into Explainability and Growth agents sequentially since those depend on the first three.

---

## 3. Tech Stack by Layer

### 3.1 Client Layer

**Mobile (MSME-facing)**

- Flutter 3.x, Dart
- State management: Riverpod (not BLoC - less boilerplate for a 12-week build)
- Charts: Syncfusion Flutter Charts (fl_chart is fine too, Syncfusion has better financial chart templates)
- Networking: Dio with interceptors for auth token refresh
- Local cache: Hive (for offline score viewing)

**Web dashboard (Bank/Loan Officer-facing)**

- Next.js 15 (App Router), TypeScript
- UI: shadcn/ui + Tailwind
- Charts: Recharts or Tremor (Tremor is built specifically for financial dashboards)
- Data fetching: TanStack Query
- Auth: NextAuth or Clerk

Reasoning: the MSME owner and the loan officer have fundamentally different UX needs (mobile-first simple score view vs. desktop-dense risk analytics). Don't force one Flutter codebase to serve both. This is also a stronger demo story for judges: two purpose-built clients against one backend.

### 3.2 API Gateway

- Kong (open source) or Traefik if you want something lighter for a hackathon deployment
- Handles: JWT validation, rate limiting, request routing to microservices
- Traefik is faster to set up with Docker labels, recommend it for the 12-week timeline

### 3.3 Backend Services

- FastAPI (Python 3.12) across all services for consistency and shared Pydantic schemas
- Async endpoints throughout (async def + asyncpg, not psycopg2)
- Auth service: FastAPI + fastapi-users or a custom JWT + refresh token flow
- Consent Manager service: tracks DPDP-compliant consent artifacts, separate from auth
- Report Service: renders PDF health cards (WeasyPrint or ReportLab)

### 3.4 Agent Orchestration

- CrewAI or LangGraph for multi-agent coordination. LangGraph is the better fit here because the agent flow is a DAG with conditional edges (Fraud Agent flags -> skip Growth Agent optimistic projections), not a free-form crew conversation.
- Each agent is a LangGraph node wrapping a call to its own FastAPI microservice, not the agent logic embedded directly in the orchestrator. Keep the orchestrator thin.
- Message bus between orchestrator and agents: NATS (lightweight, easy to run locally for a hackathon) or Kafka if you want to show production-grade event streaming in your pitch.

### 3.5 ML / AI Model Stack

| Agent                          | Model(s)                                                               | Library                                                                     |
| ------------------------------ | ---------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Financial Agent                | Gradient boosted ensemble for score components                         | XGBoost, LightGBM, CatBoost                                                 |
| Financial Agent (missing data) | Bayesian network for imputation and uncertainty bounds                 | **pgmpy** or PyMC                                                           |
| Industry Benchmark Agent       | Sector clustering + retrieval                                          | scikit-learn (KMeans/GMM) + Qdrant for nearest-sector retrieval             |
| Cashflow Forecast              | Temporal Cashflow Transformer (custom) or Temporal Fusion Transformer  | PyTorch, PyTorch Forecasting                                                |
| Fraud Agent                    | Isolation Forest + AutoEncoder anomaly detection                       | scikit-learn, PyTorch                                                       |
| Explainability Agent           | SHAP values -> LLM natural language rendering                          | SHAP, LIME, + hosted LLM API (Claude or GPT-4 class model) for the NL layer |
| Growth Advisor Agent           | Counterfactual scoring (re-run Financial Agent under perturbed inputs) | Same XGBoost/Bayesian stack, just re-invoked with modified feature vectors  |

pgmpy is worth calling out specifically for the Financial Agent's imputation layer. A Bayesian network models the causal structure between GST compliance, cashflow stability, EMI burden, and debt capacity explicitly, so when GST data is missing you get a calibrated posterior distribution over the score rather than a silently wrong point estimate from a tree model with zero-filled inputs. This is also a strong differentiator to say out loud to judges: most teams will do XGBoost-only and call it "AI risk scoring." Explicit uncertainty quantification through a probabilistic graphical model is the kind of technical depth that separates a winning submission from a template one.

For the What-if Simulator (Module 8), don't retrain anything live. Precompute a local sensitivity surface around the current feature vector when the score is generated, then the simulator interpolates on that surface for instant response. Full re-inference on every slider drag will feel slow in a live demo.

### 3.6 Data Layer

- **PostgreSQL 16** as system of record
- **TimescaleDB extension** on top of Postgres for the cashflow time-series tables (transactions, monthly aggregates). This gets you time-bucketed queries and compression for free without adding a second database.
- **Redis 7** for session cache, Celery/Arq broker, and caching industry benchmark lookups (these change rarely, cache aggressively)
- **Qdrant** for vector storage - used for sector-benchmark retrieval and for RAG grounding in the Explainability Agent's natural language generation
- **MinIO** (S3-compatible, self-hostable) for report PDFs and raw document storage; swap to AWS S3 for production
- **pgvector** is a legitimate alternative to Qdrant if you want to avoid running a second database for the hackathon - one less service to deploy and debug under time pressure

### 3.7 DPI Integration Layer

India-specific financial data infrastructure. For a hackathon, use sandbox/mock endpoints; the architecture should still be real.

- **Account Aggregator (AA)**: Setu AA, Finvu, or OneMoney sandbox. Setu has the most hackathon-friendly docs and a working sandbox.
- **OCEN**: Setu's OCEN sandbox for loan origination flow
- **GST verification**: Setu GST or KarzaHQ APIs for GSTIN validation and return status
- **eKYC (Aadhaar/PAN)**: Setu or Digio sandbox for verification flows (never store raw Aadhaar numbers, store only the verification hash/token returned by the provider)
- **ULI**: RBI's Unified Lending Interface is still rolling out nationally. Build the adapter interface now, stub the actual calls, and say so plainly in your pitch. Judges will respect an honest "ULI adapter, sandbox unavailable" over a fabricated integration.

Build a single `DPIAdapter` interface in the backend with one implementation per provider, so swapping Setu for Finvu later is a config change, not a rewrite.

### 3.8 Security and Compliance

- TLS 1.3 everywhere, HSTS on the gateway
- AES-256 at rest for the database volume
- Field-level encryption for PII (PAN, Aadhaar tokens) using envelope encryption via HashiCorp Vault or AWS KMS - don't rely on disk encryption alone for these fields
- RBAC: Casbin (Python-native, integrates cleanly with FastAPI) or Open Policy Agent if you want a language-agnostic policy layer
- Audit log: append-only table, hash-chained (each row's hash includes the previous row's hash) so tampering is detectable without needing a full blockchain
- DPDP Act 2023: model your consent records as explicit data-fiduciary/data-principal artifacts with purpose, scope, and expiry fields. This maps directly onto the Consent Manager module and is worth a dedicated slide, since RBI FREE-AI and DPDP compliance are explicit judging criteria in the source brief.

### 3.9 Infrastructure and DevOps

- **Docker** for all services, one Dockerfile per microservice
- **Kubernetes**: k3s for a lightweight local/demo cluster, migrate to EKS/AKS/GKE for production. Don't over-engineer this for the hackathon demo itself - a docker-compose stack is fine to run live, k8s manifests in the repo demonstrate production readiness to judges without needing a live cluster.
- **CI/CD**: GitHub Actions - lint, test, build image, push to registry
- **IaC**: Terraform for cloud resources if you go beyond docker-compose
- **Observability**: Prometheus + Grafana for metrics, Loki for logs, OpenTelemetry for distributed tracing across the agent calls (useful for debugging why a score took 8 seconds)

---

## 4. Core Database Schema (Postgres)

```
users            (id, phone, aadhaar_token, pan, role, created_at)
businesses       (id, user_id, name, sector, gstin, turnover_band, employees, years_active, location)
consents         (id, user_id, purpose, scope, granted_at, expires_at, revoked_at)
transactions     (id, business_id, ts, amount, category, source, TIMESCALEDB HYPERTABLE)
gst_returns      (id, business_id, period, filed_on_time, tax_liability, itc_claimed)
loans            (id, business_id, lender, principal, emi, status, opened_at, closed_at)
scores           (id, business_id, computed_at, overall_score, liquidity, cashflow,
                  stability, compliance, risk_level, model_version)
score_explanations (id, score_id, strengths[], weaknesses[], risk_drivers[], shap_payload jsonb)
fraud_flags      (id, business_id, flag_type, severity, detected_at, resolved boolean)
benchmarks       (id, sector, metric_name, avg_value, percentile_buckets jsonb)
credentials      (id, score_id, issuer_did, subject_did, vc_jwt, issued_at, expires_at, revoked boolean)
audit_log        (id, actor_id, action, resource, prev_hash, curr_hash, ts)
```

`transactions` as a TimescaleDB hypertable is the one non-obvious choice worth defending in a Q&A: it gives continuous aggregates for the cashflow timeline (Module 7) without a separate OLAP system.

---

## 5. API Design

- REST, versioned under `/v1`, OpenAPI/Swagger auto-generated by FastAPI
- Key endpoints:
  - `POST /v1/consent` - initiate AA/GST consent flow
  - `POST /v1/score-computations` - creates an asynchronous computation resource
  - `GET /v1/score-computations/{computation_id}` - polls computation status
  - `GET /v1/scores/{score_id}` - retrieves a completed score + explanation
  - `GET /v1/businesses/{business_id}/scores` - paginated score history
  - `POST /v1/scores/{score_id}/simulate` - what-if simulator, returns delta score
  - `GET /v1/benchmarks/{sector}` - cached sector benchmarks
  - `POST /v1/credentials/{score_id}/issue` - issue signed verifiable credential
  - `GET /v1/credentials/{id}/verify` - verify a presented credential
- Score computation is always `202 Accepted` + job id, polled or pushed via WebSocket. Never make the client wait synchronously on a multi-agent pipeline.
- Consider a thin GraphQL layer (Strawberry, since you're already in FastAPI/Python) in front of the bank dashboard specifically, since loan officers need flexible aggregate queries across many businesses that a fixed REST shape handles poorly.

---

## 6. Portable Verifiable Credential Layer (differentiator)

This is the piece most competing teams will not build, and it is a natural extension of the Bayesian scoring core: a score is only useful to the MSME if they can carry it to a different lender without re-running the entire onboarding flow.

- Model the Financial Health Score as a **W3C Verifiable Credential**
- Issuer: Crux platform DID (`did:web` is sufficient for a hackathon, no need for a ledger)
- Subject: MSME's DID, generated at onboarding (`did:key` for simplicity)
- Signing: Ed25519 signature, using a standard VC-JWT or JSON-LD proof format
- Payload: overall score, component scores, model version, computation timestamp, and an expiry (health scores go stale, cap validity at 90 days)
- Verification: any bank can verify the signature against the issuer's published DID document without calling back into Crux's database, which is the actual value proposition over a plain PDF report - it is cryptographically checkable and tamper-evident, not just exportable.
- Libraries: `did:key` and VC issuance can be done with `pyjwt` + `cryptography` directly for a hackathon (skip a full DID framework, it is overkill for a 90-day validity credential), or use `didkit` if you want standards-library correctness.
- This maps cleanly onto your existing Bayesian scoring, since the credential can carry the posterior confidence interval alongside the point score, letting a receiving lender see calibrated uncertainty rather than a bare number.

Pitch framing: "the score is not a number you show a bank, it is a signed credential the MSME owns."

---

## 7. Scalability Strategy

- Every agent scales independently via Kubernetes HPA on CPU/queue depth, not as a monolith
- Score computation is queue-based (Celery with Redis broker, or Arq for a fully async-native queue) so a spike in requests queues rather than timing out
- Model inference separated from API serving: run models behind BentoML or Ray Serve so GPU/CPU-heavy inference scales independently of the lightweight FastAPI request handlers
- Read replicas for Postgres once transaction volume grows, PgBouncer for connection pooling from the start
- Redis cluster mode once cache size exceeds a single node's comfortable memory
- Industry benchmarks are read-heavy and change infrequently: cache at the edge (CDN or Redis with long TTL), invalidate on a scheduled batch job rather than per-request computation
- Horizontal scaling path: docker-compose (hackathon demo) -> k3s single-node (pilot) -> managed k8s multi-node with autoscaling (production)

---

## 8. Repository Structure

```
crux/
  apps/
    mobile/              # Flutter app
    dashboard/           # Next.js bank dashboard
  services/
    gateway/             # Traefik config
    auth/
    consent/
    financial-agent/
    industry-agent/
    fraud-agent/
    explainability-agent/
    growth-agent/
    orchestrator/        # LangGraph DAG definition
    credential-service/  # VC issuance/verification
    report-service/
  ml/
    notebooks/
    training/
    models/              # versioned model artifacts
  infra/
    docker-compose.yml
    k8s/
    terraform/
  docs/
    api/
    architecture/
```

Monorepo with per-service Dockerfiles keeps the demo deployable as one `docker-compose up` while still reading as microservices architecture to judges inspecting the repo.

---

## 9. 12-Week Build Mapped to Stack

| Phase                  | Weeks | Stack focus                                                                                    |
| ---------------------- | ----- | ---------------------------------------------------------------------------------------------- |
| Research & Planning    | 1     | Finalize DAG for orchestrator, API contracts in OpenAPI, schema design                         |
| UI/UX Prototype        | 2     | Flutter screens with mock data, Next.js dashboard shell                                        |
| Backend Foundation     | 3-4   | Auth, consent, Postgres schema, FastAPI skeletons, DPIAdapter mock implementations             |
| Data Pipeline          | 5-6   | TimescaleDB ingestion, Bayesian imputation with pgmpy, feature engineering                     |
| AI & Analytics         | 7-8   | XGBoost scoring, SHAP explainability, fraud anomaly models, benchmark clustering               |
| Smart Features         | 9     | What-if simulator (precomputed sensitivity surface), Growth Coach chatbot, credential issuance |
| Integration & Security | 10    | End-to-end wiring, Vault/KMS for PII fields, audit log, RBAC                                   |
| Testing & Demo         | 11    | Load test the orchestrator path, generate synthetic MSME demo dataset, rehearse what-if demo   |
| Final Polish           | 12    | Deployment, architecture diagrams, pitch deck, demo video                                      |

---

## 10. Fastest Path to a Live Hackathon Demo

If time-constrained, skip self-hosting infra and use managed free tiers:

- Backend services: Railway or Render (both deploy FastAPI + Docker trivially)
- Postgres + pgvector: Supabase (managed, has pgvector built in, skip standing up Qdrant separately)
- Redis: Upstash (serverless Redis, no ops)
- Frontend dashboard: Vercel (native Next.js hosting)
- Mobile: Flutter build run locally for the demo, no need to publish to app stores
- LLM calls for explainability NL generation: hosted API (Claude or GPT-4 class) rather than self-hosting a model, saves the GPU/inference-ops problem entirely for a 12-week timeline

This gets you a genuinely deployed, publicly reachable system for the demo without burning build time on infrastructure that judges will not directly evaluate.
