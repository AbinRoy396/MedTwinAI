# V3.2 failure recovery matrix

ID | Numerical | Evidence gap | Work or related study | Next action
--- | --- | --- | --- | ---
1 | FAIL | Generated renal training. Historical specificity zero | ckd | External CKD panel
3 | FAIL | CheXpert multi-label endpoint. Border experiment addresses another task | Different image target tested only | Secure labeled training images
4 | FAIL | Generated development differs from the public benchmark | diabetes | Separate Pima panel
6 | BLOCKED | Five-label roster missing. Rhythm codes cannot supply negatives | No matching refit | Recover five-label training IDs
7 | BLOCKED | Missing paired modalities, timing and outcome | Scoped encounter checks | Link same encounter
9 | FAIL | Clinical coding and cohort shift require site checks | heart | New keyed cardiac site
10 | FAIL | Generated liver training with uncertain lab equivalence | liver | Verify ILPD labs and targets
11 | FAIL | Historical recall shortfall. New operating point also loses sensitivity | ILPD family study | Improve recall on development data
12 | BLOCKED | Display order differs from fitted classes and ADR outcomes lack adjudication | Exposure checks | Adjudicate exposures and controls
13 | BLOCKED | Minor interaction class absent from fitted classes | Concurrency checks | Grade co-exposures
14 | BLOCKED | Class mapping requires adapter and treatment follow-up unavailable | Follow-up checks | Link treatment and follow-up
15 | BLOCKED | No matched presentation fields and outcome at prediction time | No matching refit | Collect ten presentation fields
17 | BLOCKED | Release endpoint lacks onset timing and compatible longitudinal fields | Different hourly task | Adjudicate onset and risk sets
18 | BLOCKED | Prospective index and incident stroke unavailable | Prior status only | Follow stroke-free cohort
19 | FAIL | Legacy preprocessing contamination unresolved for the original | Seven-feature transfer study only | Refit without full-data imputation
20 | FAIL | Historical false alerts and missed positive stays | EMA study on separate estimator | Reduce missed events and alarms
21 | FAIL | Many false alarms at the shipped low cutoff | stroke | Reduce historical false positives
23 | FAIL | Repeated symptom profiles require subject reconciliation | No matching refit | Verify repeated profiles
25 | FAIL | Border changes expose sensitivity in a separate image comparator | Contrast stress | Independent radiograph panel
26 | FAIL | Device shift and noise sensitivity unresolved | ecg | Validate noise and misses
27 | FAIL | Hourly false alerts and missing adjudicated onset | EMA study | Reduce hourly false alarms
28 | FAIL | Low sensitivity on later prior-status survey | Prior status study | Reduce missed historical cases
