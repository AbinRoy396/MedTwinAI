# AI Data Area

This directory is reserved for the AI/ML workflow. Raw patient-level datasets must not be committed to the repository.

## Layout

```text
ai/data/
  raw/          # local-only source files; ignored by Git
  processed/    # reproducible derived datasets; ignored by Git unless explicitly approved
  README.md
```

## Dataset selection checklist

Before adding a dataset locally, record:

1. Dataset name, source URL or citation, version, and download date.
2. Licence and whether the intended academic/demo use is permitted.
3. Target label definition and positive class.
4. Cohort, sample size, collection setting, and missing-data profile.
5. Candidate features, units, and expected value ranges.
6. Known limitations, representation gaps, and possible sources of bias.

Store this information in `docs/dataset-card-heart-risk.md` during Phase 2. Never add patient-identifying information, credentials, or raw restricted data to Git.
