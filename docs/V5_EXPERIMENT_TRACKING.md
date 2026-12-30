# V5 offline experiment tracking (4.67)

The selected diabetes development refit can create a private, content-addressed experiment receipt. It records the exact source and study SHA-256 values, output artifact and aggregate receipt hashes, original model lineage, training and preprocessing configuration, seeds, four-fold selection, selected development Brier score and cutoff, training duration, dependency and hardware versions, source commit, and hashes of the executing source files. The record contains no dataset rows, patient identifiers, filenames or private paths. The candidate is research-only and unavailable to the runtime registry. The reserved holdout is not evaluated by this refit. No independent or clinical acceptance is implied.

Historical experiment records remain untouched. Earlier experiments without a complete training manifest cannot acquire missing lineage retrospectively from this utility.

Run privately with an already authorized local source and its matching aggregate study JSON. Choose fresh destinations outside the repository:

```powershell
$env:PYTHONPATH='.'
.venv/Scripts/python.exe -m scripts.v5_candidate --source '<private-source.arff>' --study '<study.json>' --artifact '<private-output/candidate.joblib>' --receipt '<private-output/receipt.json>' --manifest '<private-output/experiment.json>'
.venv/Scripts/python.exe -m scripts.v5_experiment --verify '<private-output/experiment.json>' --source '<private-source.arff>' --study '<study.json>' --artifact '<private-output/candidate.joblib>' --receipt '<private-output/receipt.json>'
```

To verify after moving the bundle, provide the new paths for all four roles. The verifier checks every byte digest, the recorded code bytes, environment, partition and acceptance restrictions, aggregate receipt and study agreement, then refits the selected development procedure and compares the deterministic synthetic probe probabilities and selection metrics. A changed code version, dependency environment, study, source, candidate, or receipt requires a new tracked run; the old receipt remains evidence of the old run. Only run replay on artifacts created by a trusted local process because joblib deserialization executes Python code.

The synthetic regression covers a full refit, relocation, missing and corrupt artifacts, a rehashed incompatible configuration, incomplete metadata, private destination restrictions and exclusive write cleanup. It does not establish model accuracy on real patients.

Verification command run on Windows:

```powershell
$env:PYTHONPATH='backend;.'
.venv/Scripts/python.exe -m pytest backend/tests/test_v5_experiment.py backend/tests/test_v5_offline_paths.py -q -rs --tb=short
```

Result: 7 passed, 3 warnings. No restricted dataset was read. Existing 28 original artifacts and all historical results remain unchanged.
