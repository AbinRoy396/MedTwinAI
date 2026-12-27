# V5 residual requirements at 7c2673d

V4 and V5 phase IDs use the register number followed by the original row number. Shared work items link related objectives without extending a pass to every related phase. The JSON records the individual criteria, prior observations, related implementation and test entry points. Those entry points do not establish complete coverage. Historical results retain their original scope.

Local verification with backend on PYTHONPATH ran the following pytest selection under Python 3.12.

~~~powershell
.venv/Scripts/python.exe -m pytest backend/tests/test_v41_engineering.py backend/tests/test_v5_twin_replay.py backend/tests/test_v5_development_review.py backend/tests/test_twin_forecast.py backend/tests/test_twin_multidisease.py backend/tests/test_twin_simulation.py -q -rs --disable-warnings --tb=short
~~~

91 passed, 26 warnings and one authenticated PostgreSQL skip. [Push](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52074112464) and [PR](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52074116815) passed on Linux. Windows Docker Desktop verification remains separate. Linear explanations cover the development procedure. The exact private refit needs its own stability check.

## Open work

A and B can proceed internally. C needs the named environment. D requires authorized data or training documentation. E needs an independent reviewer. H records a negative trial with an unmet performance objective. Owner-excluded academic entries have no engineering action. No separate duplicate pass was assigned where scopes differ.

Task | Open phases | Class | Requirement and next action
--- | --- | --- | ---
inventory | 4.2 | A | Trace each binary to feature and class contracts
capacity | 4.4, 4.6, 4.7, 4.10, 4.11, 5.17, 5.19 | D | Obtain custodian verification of patient exclusions and at least 139 compatible pneumonia positives before freeze
radiographs | 4.5, 5.18 | D | Compare authorized CR and DX acquisitions against frozen quality rules
candidates | 4.8 | A | Link every legacy candidate to its archived transform and threshold
registry | 4.9, 4.68, 5.37 | A | Enforce approved digest and labels at runtime for every loader
contracts | 4.12, 5.4 | D | Recover authoritative missing preprocessing and label contracts from original trainers
consistency | 4.13, 4.85, 4.90 | A | Cross-check all historical decisions against source definitions and resolve differences
sources | 4.14, 4.15, 4.18, 5.8, 5.53 | D | Register a permitted source with equivalent features, codes, units and subject exclusions
leakage | 4.16, 4.17 | A | Extend identity and exposure validation to all acquisition adapters
renal | 4.19, 5.10 | D | Acquire an external renal panel with verified reference outcomes and aligned assay units
diabetes | 4.20, 5.11, 5.52 | D | Replicate locked refit tradeoffs on disjoint diabetes subjects after verifying input representation
coronary | 4.21, 5.12 | D | Verify chest pain, resting ECG and cholesterol mappings across an unseen coronary site
hepatic | 4.22, 5.13 | D | Verify liver assays and disease definition at a new site
stroke | 4.23, 5.14 | D | Obtain incident stroke dates after index with pre-index features and censoring
sepsis | 4.24, 4.35, 5.15 | D | Obtain external stays with onset, timestamps and patient-days for alert and delay analysis
medication | 4.25, 5.30 | D | Obtain dose, timing, interaction adjudication and observed response follow-up
ecg | 4.26, 5.21 | D | Recover training exclusions and five independent label definitions with lead contracts
training | 4.27, 4.65, 5.9 | A | Generalize fold-local transformations and selection across remaining endpoints
features | 4.28, 4.54 | B | Measure ablation and feature stability on identical grouped development splits
cost | 4.30 | B | Estimate class-specific error costs at prespecified thresholds
tabular | 4.32 | B | Compare suitable learners with paired development uncertainty
signal | 4.33, 5.20 | D | Test known recording devices and lead order on independent subjects
transfer | 4.34 | D | Verify compatible pretrained image weights and a disjoint acquisition site
survival | 4.36 | D | Obtain censoring and event times before fitting time-to-event models
ensemble | 4.37 | B | Construct grouped out-of-fold meta-features and measure base error correlation
calibration | 4.38, 4.58, 5.33 | D | Validate frozen probabilities against new labels with reliability intervals
state | 4.40, 5.23 | A | Verify identity and provenance propagation across all event types
forecast | 5.26 | H | Evaluate shift and uncertainty jointly before runtime promotion
filter | 4.46 | B | Compare noise models for irregular time gaps and report sensitivity
sequence | 4.47 | D | Obtain enough linked longitudinal histories for disjoint sequence learning
simulation | 5.27 | D | Verify bounded comparisons on external longitudinal trajectories
encoders | 4.49 | A | Verify timestamped modality encoders and missing masks
linkage | 4.50, 4.51, 5.28 | D | Obtain consented patient and encounter linkage with aligned outcomes and modality timestamps
shap | 5.32 | B | Recheck attribution fidelity and background stability on the exact private refit
attribution | 4.57, 5.22 | E | Obtain blinded expert localization review against reference annotations
intervals | 5.29 | D | Measure empirical coverage on external linked histories
shift | 4.60, 5.34 | D | Obtain a site-shift challenge set with separate reference and monitoring periods
subgroups | 4.62 | D | Obtain sufficient subgroup counts and verified outcomes for uncertainty bounds
monitoring | 4.63, 5.36 | D | Verify drift alarm timing prospectively on representative windows
safety | 4.64, 5.45 | A | Exercise malformed outputs and unsupported combinations across adapters
tracking | 4.67, 5.40, 5.59 | A | Replace machine-specific private paths and verify relocatable replay
linux | 4.69, 5.2, 5.46, 5.47 | C | Reproduce optional Linux OCR, isolated workers and artifact-driven checks in a disposable environment
hardware | 4.70, 5.39 | C | Benchmark sustained mixed precision and memory pressure on a second GPU
throughput | 4.72, 5.43 | A | Measure latency percentiles under sustained concurrent requests
cache | 4.73 | A | Measure cache eviction, model revalidation and worker cleanup under pressure
api | 4.74, 5.5, 5.38, 5.41 | A | Exercise worker exhaustion, restart and scope rejection across workspace routes
workspace | 4.77, 5.42, 5.49, 5.57 | C | Reproduce clean Windows Docker Desktop startup and migration with disposable volumes
external | 4.80, 5.51, 5.54 | D | Freeze each endpoint and obtain previously unseen cohorts with subject exclusion proof
statistics | 4.81, 4.82, 5.16 | D | Obtain paired predictions by independent subject and compute patient-level intervals
robustness | 4.83 | B | Repeat ablations on multiple development perturbation levels
review | 4.86, 5.60 | E | Obtain independent engineering and scientific sign-off with documented findings
software | 4.87, 5.55, 5.58 | A | Exercise remaining authenticated scenarios and full guided synthetic demo
rules | 5.31 | E | Obtain independent pharmacist review of each rule and withholding reason
security | 5.44 | E | Obtain independent application security and access-control review
ui | 5.56 | A | Inspect all entry points for unavailable capabilities and enforce disabled states
