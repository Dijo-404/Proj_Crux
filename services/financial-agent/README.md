# Financial agent

Owns normalized feature preparation, Bayesian handling of missing data, baseline
financial scoring, component scores, and confidence bounds. Training and
evaluation code lives in `ml/`; this service owns deployable inference behavior.

- **Owner:** financial-model lead
- **Output:** versioned score facts and uncertainty, never an unexplained number
- **Invariant:** the model and input/provenance versions are recorded per score
