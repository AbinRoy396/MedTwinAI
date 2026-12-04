# Phase 26 pre-onset sepsis proxy evaluation

Replayed the approved Phase 25 checkpoint on its saved holdout without retraining or cutoff selection. The supplied PhysioNet label was already positive six hours before retrospective onset. When the first positive follows at least one observed negative hour, onset is inferred as six hours after that transition; that hour and later are excluded. Four stays with a positive label at the first observed row were excluded as ambiguous. This is a retrospective restriction based on the label sequence. The public files do not provide independently timestamped onset for a prospective evaluation.

| Holdout | Patients | Hours, positive | Sensitivity | Specificity | Precision | AUROC | AUPRC | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 360 | 12,615, 140 | .364 | .854 | .0272 | .638 | .0458 | .214 |
| Restricted | 356 | 12,541, 66 | .394 | .854 | .0140 | .662 | .0157 | .213 |

At the unchanged cutoff .60995, the restricted analysis detected 26 of 66 positive hours and at least one positive hour for nine of 11 eligible label-positive patients. There were 1,825 false-positive hours, or 3.51 false-alert hours per 24 label-negative observed hours. This count treats each alert hour separately. It is not the burden under a deployed alert suppression policy. Patient-cluster bootstrap intervals were .540–.785 AUROC and .0059–.0554 AUPRC. Thresholds .50 and .75 yielded 7.75 and 0.95 false-alert hours per 24 negative hours, with detection in 10 and four of 11 patients. These are descriptive operating points. The released threshold stayed fixed.

Run `python -m scripts.phase26_preonset` against the original private Phase 25 directory. No new data, clinical alerts, or automatic decisions were introduced.
