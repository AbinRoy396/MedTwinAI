# V5 acquisition and partition audit: current scope

`scripts.v5_partition_audit` operates on explicitly supplied, local in-memory records. It does not discover patients from pixels or waveforms. The caller must provide canonical subject, encounter, acquisition and content identities, the availability timestamp, task label and feature limits. Optional explicit alias maps resolve known subject, encounter and acquisition aliases before partition checks. Cyclic mappings, conflicting encounter-to-subject assignments, duplicate observation labels, cross-partition subject/encounter/acquisition/content matches, unavailable observations and invalid feature values fail closed. The existing grouped development split contract remains separate. No raw input is modified or excluded by this audit.

The new `image_signature` and `signal_signature` functions screen authorized in-memory grayscale images and waveforms using deterministic 64-bit sketches. They do not read directories, upload data, prove subject identity or infer a clinical outcome. A cross-partition Hamming distance of at most two is a **suspected** duplicate and blocks the default audit pending adjudication. `block_suspects=False` returns aggregate suspect counts for review, while `independent_validation` remains false. The sketches are conservative heuristics: similar findings can trigger false positives and altered acquisitions can escape detection. Exact content SHA-256 and verified identity remain mandatory.

Synthetic fixtures cover an alias crossing partitions, same acquisition under a different filename, same-day label conflicts, encounter assignment conflicts, nearly identical images, gain-scaled waveform copies, invalid inputs and privacy of aggregate output. The focused command passed 2 tests with 2 warnings:

```powershell
$env:PYTHONPATH='backend;.'
.venv/Scripts/python.exe -m pytest backend/tests/test_v5_partition_audit.py -q --disable-warnings --tb=short
```

**Remaining 4.16 and 4.17 criteria:** Existing public and historical acquisition adapters do not uniformly supply verified cross-source patient aliases, encounter IDs, acquisition IDs, raw image/signal comparators, task-specific target-proxy definitions, transformation/exclusion ledgers and locked preprocessing manifests. The new generic screen cannot establish those facts retroactively. Integrate each compatible adapter when its authorized custodian supplies the identifiers and signatures; keep any cohort with unresolved identity or suspected duplicates outside independent acceptance. No restricted dataset was accessed for this change.
