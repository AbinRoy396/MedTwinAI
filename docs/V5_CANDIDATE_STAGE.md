# Private offline candidate staging (4.68)

The seven application-supported adapters remain bound to the pinned original registry and release manifest. `scripts.v5_candidate_stage` adds a **separate private research ledger** for explicit candidate selection and rollback during offline replay. Registration checks the original model ID and exact feature schema, bounds the artifact size, hashes the binary, stores it under a content-addressed name and appends a chained event. It does not deserialize the file or modify any runtime registry. Selection verifies artifact bytes against the recorded SHA-256 before appending an `offline_replay_only` event. Rollback appends a new event selecting the preceding verified candidate. A missing or changed selected binary raises an error; the caller may then explicitly roll back to the prior intact binary. Both clinical approval and runtime availability remain false.

Every event records only model lineage, version, source-independent feature names, preprocessing recipe identifier, threshold, digest and governance state. It does not store the source path or dataset rows. The event-chain head should be archived externally if tamper evidence against wholesale local history rewriting is required. Joblib binaries are code-bearing: an operator may deserialize only a trusted locally created artifact after independent verification. The stage itself never deserializes candidates.

Use fresh private paths outside the repository. These commands do not select or deploy a clinical model:

```powershell
$env:PYTHONPATH='.'
.venv/Scripts/python.exe -m scripts.v5_candidate_stage --stage '<private-stage>' register --version 'candidate-a' --source '<private-candidate.joblib>' --model-id 4 --threshold 0.5 --preprocessing 'median-robust-v1'
.venv/Scripts/python.exe -m scripts.v5_candidate_stage --stage '<private-stage>' select --version 'candidate-a'
.venv/Scripts/python.exe -m scripts.v5_candidate_stage --stage '<private-stage>' status
.venv/Scripts/python.exe -m scripts.v5_candidate_stage --stage '<private-stage>' rollback
```

The rollback command requires a preceding selected candidate and verifies that its bytes are still intact. It never falls back automatically. Version identifiers cannot be reused. The synthetic regression exercises two serialized artifacts, selection, byte-preserving replay, missing and corrupt artifacts, changed and rehashed event metadata, duplicate versions, schema mismatch and rollback. No patient data or private model binary was used in testing.
