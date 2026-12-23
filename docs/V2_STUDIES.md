# V2 offline error and reliability studies

All comparisons are exploratory. No candidate was selected, calibrated for use or promoted. Keep automated ECG diagnosis WITHHELD. Results inherit the [v170 source manifests, locks, feature definitions, model comparisons and data limitations](V170_MASTER_PROGRESS.md). The [aggregate study](../ai/evaluation/v2/study.json) and [image diagnostics](../ai/evaluation/v2/study_image.json) record checksums, counts and elapsed seconds, excluding imports. The private caches are required. From commit 29e3280 plus these scripts, run in the v170 CPU environment on Windows.

```powershell
D:/MedTwinAI-v170/env/Scripts/python.exe -m scripts.v2_study
D:/MedTwinAI-v170/env/Scripts/python.exe -m scripts.v2_study_image
uvx ruff check --select F scripts/v2_study.py scripts/v2_study_image.py
```

## V2-T1 and T10. Development feature controls

The original classifiers had weak ranking, including zero renal specificity and zero liver sensitivity on the exposed release benchmarks. The v170 liver nested estimate also missed three targets. Neither threshold tuning nor inspection of the saved final model can isolate the effect of lab transformations, hence small fixed-model development fits. The unresolved hypotheses are missingness shortcuts for CKD and lab skew for ILPD. There is no established implementation fix or new keyed cohort. Budget under several minutes CPU, no GPU required.

Use the pinned public development subsets, excluding both prior holdouts by profile. Reuse the v170 five outer stratified profile folds with seed 170. Each fit uses training-only mean imputation with missing indicators, standardization, balanced logistic regression C=.25, 2,000 iterations maximum, cutoff .5. This is a controlled ablation with different operating rules from the earlier nested selection. Compare identical folds, no hyperparameter search. The negative control permutes labels once with seed 201 and has no inferential significance. Equal profiles cannot establish patient identity. These temporary fold estimators have no deployable model binary.

Study | Accuracy | Sensitivity | Specificity | AUROC | Brier
---|---:|---:|---:|---:|---:
CKD all | .9956 | .9931 | 1 | 1 | .0082
CKD missingness alone | .8210 | .7862 | .8810 | .8530 | .1406
CKD omit al, sc, bu, sg, su | .9913 | .9862 | 1 | .9998 | .0132
CKD shuffled | .4454 | .4483 | .4405 | .4411 | .3078
ILPD all | .6378 | .5833 | .7684 | .7271 | .2126
ILPD log(1+x) on all inputs | .6471 | .6096 | .7368 | .7264 | .2117
ILPD omit both bilirubins | .6223 | .5877 | .7053 | .7165 | .2168
ILPD missingness alone | .7090 | .9956 | .0211 | .4660 | .2497
ILPD shuffled | .5418 | .5614 | .4947 | .5454 | .2549

CKD has 145 positives among 229 profiles/rows. Strong missingness ranking merits a source-specific missingness and timing audit before accepting apparently perfect discrimination. Other labs remain after the reduced-feature probe. ILPD has 228 positives among 323 records. A mostly positive classifier can attain about 71% accuracy while losing almost all specificity. The log transform barely changes ranking and does not meet sensitivity or AUROC criteria. Require independent unit verification, measurement timing, reference labels and patient keys. No patient-level uncertainty claim for these folds.

## V2-E26. Binary ECG error attribution

The previously exposed 400 PTB-XL subjects were reconstructed with the original checksum and ordering checks and frozen binary .34 cutoff. Recomputed predictions matched the score cache within numerical tolerance. Of 45 missed abnormal recordings, one was quality-rejected. The other 44 passed screening. Among overlapping reference groups, the binary model missed 18/87 MI, 11/98 STTC, 14/79 CD and 6/44 HYP. These are counts of failed binary abnormality detection among tagged subjects. They cannot validate five separate diagnoses. The paired exact two-sided McNemar test on correctness versus original 26 gave p=.0000655. This exploratory comparison has no multiplicity correction and cannot override failed sensitivity.

Use 100 Hz inputs and the frozen 0.5-23 Hz filter and lead dispersion normalization. Without perturbation 386/400 were retained. Gain x1.25 reduced retention to 366 with unchanged aggregate sensitivity and specificity. Zeroing the first lead and adding independent Gaussian noise of SD .1 in decoded units were tested separately. Each perturbation caused complete rejection. Ungated sensitivity/specificity were .106/1.000 and .880/.563 respectively. Gated conditional accuracy is undefined at zero coverage. The diagnostic stress path must never serve as an inference fallback.

## V2-I25. Exposed PneumoniaMNIST image sensitivity

Repeat the pinned 28x28 grayscale loader, uint8 range scaling and stored training standardization. Perceptual difference hash filtering at Hamming distance <=2 excluded 131 validation and 175 test records against earlier retained splits. The 449 remaining test rows still lack patient linkage. Reconstructed CPU scores and truth matched the private test cache.

Positive-logit Grad-CAM uses spatial mean gradients at the last residual block and a rectified channel sum. All 449 maps had positive mass. The outer ring of the 7x7 maps covered 48.98% of cells but held mean 60.46% of mass. Adding Gaussian noise of SD .025 after standardization (seed 201) gave mean cosine .99982 and zero decision changes. Replacing the outer two input pixels on every side with the training mean increased false positives from 115 to 153 and left zero misses. This intervention can create its own artifacts. It warrants stratification by acquisition and border style on a new patient-linked set. Neither activation nor stability demonstrates anatomical localization or causality.

## V2-R. Calibration and coverage

Use the saved CNN, GRU, historical stroke challenger and ECG scores. Exploratory logistic calibration of truth on clipped score log-odds uses C=1e6, clipping at one part per million. Never apply these fitted coefficients to patient predictions. Estimated slope/intercept pairs were 1.143/-2.603, .904/-2.564, .952/-3.269 and 1.005/+.656 respectively. Record-level GRU estimates weight longer stays more heavily. See the prior stay bootstrap for uncertainty. Survey results address prior stroke only. In particular the age failure described in the [previous report](V170_MASTER_PROGRESS.md) remains unresolved.

The JSON measures retained counts, errors and rejected positives for absolute distances from each frozen threshold of 0, .05, .10 and .20. At .10 the GRU retained 864 of 12,615 hours and made 834 errors on those retained hours. Its .094 cutoff means this rule retained only positive calls. The ECG candidate retained 336 of 400 with 50 errors, dropping 29 reference positives. Margin does not establish certainty. No margin or calibration coefficient was selected for deployment. Require separately locked operating rules and independent data before estimating utility.
