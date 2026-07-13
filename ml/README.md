# Machine learning workspace

This workspace owns reproducible training, evaluation, approved notebooks, model
cards, and artifact metadata. Deployable HTTP/event inference wrappers remain in
the corresponding agent service.

```text
ml/
├── notebooks/    # reviewed exploration using synthetic/approved data
├── training/     # deterministic data preparation and training pipelines
├── evaluation/   # calibration, baseline, subgroup, and regression evaluation
└── artifacts/    # metadata only; large model files are ignored
```

Every promoted model needs data provenance, a model card, metrics against a
baseline, an artifact digest, a model version, and a reproducible promotion
process. Large artifacts must use an artifact store rather than normal Git.
