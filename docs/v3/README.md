# MedTwinAI research edition

The prototype lets a researcher compare a synthetic trajectory with observed measurements, inspect missing evidence and review why a model result remains withheld. The chart is illustrative. No model is authorized for clinical use.

## Run the fictional demonstration

Use a clean checkout, Node 22, Windows PowerShell and a free loopback port 3378. Install the locked frontend dependencies and Chromium once. From the repository root run

```powershell
Push-Location frontend
npm.cmd ci
npx.cmd playwright install chromium
Pop-Location
.\scripts\v3_demo.ps1
```

The script type-checks and builds the application, starts a loopback-only server and runs six Chromium tests against intercepted API fixtures. No charts, model files or database credentials are required. To watch, use the same environment and add `--headed --debug` to the Playwright command in [the runner](../../scripts/v3_demo.ps1). Keep the environment free of production settings.

1. Compare the six numerical passes with zero independent passes. Export the filtered research records as JSON, CSV or through Print or save PDF. The [explorer](evidence-1366.png) uses aggregate metadata.
2. Rotate the [organ view](anatomy-1366.png) by keyboard and inspect the text alternative. Follow the [timeline](twin-1366.png) to the 90-day scenario. The bounds are uncalibrated.
3. Review a poor-quality synthetic ECG. Measurements and diagnosis must remain withheld. A research annotation cannot confer diagnostic approval.
4. Switch fictional patients and verify that previous ECG and medication information clears when access is denied.

## Reproduce the public checks

Use Python 3.11+ from the root. Run `python -m scripts.v3_audit` to reconcile public files, then `python -m scripts.v3_screen` to compare the synthetic near-pair counts. Only a custodian with all original local model files should add `--originals` to the audit. The option reads the pinned binary paths for SHA-256 verification. It never loads an estimator. Do not supply private medical records.

The offline screen found 2,204 pairs among 4,105 synthetic hashes in both methods. Median time over three local trials was 0.6831 seconds for exhaustive comparison and 0.00649 seconds with band indexing. The utility trades memory for speed. Clustered inputs can still cause quadratic work. A hash match cannot establish patient identity.

## Audit findings

- The [registry](../../ai/evaluation/v3/registry.csv) preserves all 28 original instances. Technical counts are 25/0/3, numerical counts 6/14/8 and independent counts 0/14/14 in PASS/FAIL/BLOCKED order. Failures retained for adverse evidence do not imply completed external studies. The original policy and model binaries remain unchanged.
- The [paired analysis](../../ai/evaluation/v3/ecg_pair.json) used 1,447 exposed development subjects. At 0.50 the average had 97 misses and 146 false alarms against 106 and 125 for the plain CNN. The exact paired p-value was 0.256. The historical producer assigns scores to the original fold indices. Aggregate matching cannot detect every within-class reorder. Future exports should bind every score vector to an ordered subject manifest kept in controlled storage. No candidate was promoted.
- [PTB-XL+](https://physionet.org/content/ptb-xl-plus/1.0.1/) derives from PTB-XL. It cannot provide an independent population for this experiment. [Prior sources and restrictions](../V25_DATASET_REGISTER.md) remain in force. No restricted download was used. Obtain verified subject exclusions, matching endpoints and lawful independent review before external testing.
- The [encounter inventory](../../backend/app/encounter_evidence.py) expects prior authorization. It does not independently authorize requests or enable fusion. Text controls and six widths were checked on selected views. Whole-application accessibility, clinician usability, cross-site calibration and general clinical safety remain open.
- Local backend suite recorded 798 passes and 119 skips. Production npm audit reported zero vulnerabilities at execution. The synthetic run passed TypeScript, build and six browser tests. Next warned about running the standalone build via next start. This runner is for local testing only. See [PR 8](https://github.com/AbinRoy396/MedTwinAI/pull/8) for commit-specific checks.

## Research and defense materials

- [Six-page manuscript](../../paper/v3/main.pdf), [LaTeX](../../paper/v3/main.tex) and [16 references](../../paper/v3/references.bib). From paper/v3 run pdflatex main, bibtex main and pdflatex main twice with IEEEtran available.
- [B.Tech report](defense/report.pdf) and [editable DOCX](defense/report.docx). Anonymous draft with no institutional signature.
- [20-slide editable deck with notes](defense/defense.pptx) and [100 viva answers](defense/VIVA.md).
- [Roadmap](../V3_MASTER_SPECIFICATION.md), [progress](../V3_MASTER_EXECUTION_TRACKER.md) and [machine-readable checkpoint](../../ai/evaluation/v3/execution_state.json).

The edition audit is an internal software consistency check. External scientific review, institutional authorization and prospective clinical evaluation remain outstanding.
