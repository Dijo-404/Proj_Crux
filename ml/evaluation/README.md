# Model evaluation

Evaluation code is organized by deployable model owner. It must run against the
real inference boundary, use versioned scenario/data inputs, and emit generated
reports under `ml/evaluation/reports/` (ignored by Git).

The first suite is
[`financial-agent/`](financial-agent/). It validates the reference scorer's
contract, rejection behavior, missing-data behavior, deterministic replay,
artifact digest, and warm latency regression budget:

```bash
cd services/financial-agent
uv sync --locked --all-extras
uv run python ../../ml/evaluation/financial-agent/run_reference_harness.py \
  --report ../../ml/evaluation/reports/financial-agent-reference-v1.json
```

These synthetic gates prove reproducibility and guardrail behavior only. A
trained candidate also needs a frozen temporal holdout, approved provenance,
baseline comparison, calibration or interval-coverage checks, missingness tests,
subgroup/proxy review with safe minimum cohort sizes, drift thresholds, and
human promotion approval. Define those release gates before comparing model
candidates on the final evaluation set.
