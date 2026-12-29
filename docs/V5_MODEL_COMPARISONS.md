# Development comparisons

Read with the [28 original rows](V5_MODEL_RESULTS.md) and [protocol](V5_PROTOCOL.md). No change to any original. Rows below describe procedures on exposed data. All other tasks retain the previous research comparison. Different predictors, cohorts and thresholds prevent claims of paired benefit. Five grouped outer folds with four inner folds select logistic or shallow boosting by Brier. Heart rows hold out each named site and remove matching profiles. Patient identity remains unverified. Use decisions for errors and continuous scores for ranking and calibration. Per-task files contain confusion counts and interval details where available.


Task | N | Accuracy | Sens | Spec | Precision | F1 | ROC | AP | Brier | ECE | FN | FP | Failed screens
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
ckd | 229 | 0.7948 | 0.7931 | 0.7976 | 0.8712 | 0.8303 | 0.8856 | 0.9466 | 0.1208 | 0.0967 | 30 | 17 | sensitivity, specificity
liver | 323 | 0.6347 | 0.6798 | 0.5263 | 0.775 | 0.7243 | 0.705 | 0.8705 | 0.1868 | 0.058 | 73 | 45 | sensitivity, specificity, auroc
stroke | 3283 | 0.7109 | 0.7311 | 0.7102 | 0.0867 | 0.1549 | 0.779 | 0.0939 | 0.0338 | 0.0034 | 32 | 917 | sensitivity, specificity
diabetes | 576 | 0.7413 | 0.806 | 0.7067 | 0.5956 | 0.685 | 0.8316 | 0.7089 | 0.1557 | 0.0282 | 39 | 110 | None (development)
cleveland | 303 | 0.7393 | 0.6043 | 0.8537 | 0.7778 | 0.6802 | 0.8247 | 0.7858 | 0.1754 | 0.0644 | 55 | 24 | sensitivity
hungarian | 294 | 0.7789 | 0.6132 | 0.8723 | 0.7303 | 0.6667 | 0.8451 | 0.7334 | 0.159 | 0.1104 | 41 | 24 | sensitivity
switzerland | 123 | 0.7642 | 0.7739 | 0.625 | 0.9674 | 0.8599 | 0.7511 | 0.9679 | 0.1308 | 0.2436 | 26 | 3 | specificity
va | 200 | 0.725 | 0.8389 | 0.3922 | 0.8013 | 0.8197 | 0.6961 | 0.8563 | 0.178 | 0.0835 | 24 | 31 | specificity, auroc

Only diabetes cleared point screens. Compared with the earlier constrained procedure, misses fell from 45 to 39 while false positives rose from 90 to 110. Separate logistic refit on 576 profiles, cutoff 0.2829000178628916, retained offline for research only. See candidate.json for digest and synthetic replay. No performance assigned to the refit. Renal workup exclusions change the task. Stroke concerns prior status only.

On exposed sepsis stays the trailing vote reduced alerts from 994 to 925 (1.87 to 1.74 per day), with 12/15 detected in each arm and 11 delayed or lost. Reject under timing rule. Binary ECG channel swap flipped 73/1447 decisions (FN 193 to 192, FP 94 to 112). Gamma 2 flipped 27/393 image decisions (FN 14 to 36, FP 6 to 3). Neither perturbation supports promotion. No valid new independent confidence interval or superiority test.

## Frozen refit and exposure checks

The logistic diabetes refit at the original digest reproduced all 576 development decision scores after preprocessing flattening. Linear SHAP log odds reconstructed to maximum error 8.89e-16, with identical repeat contributions. Alternate-row background changed the leading feature on 19 profiles. These contributions depend on the reference population and ignore dependence between predictors. No independent score. [Refit results](../ai/evaluation/v5/refit_explanation.json).

Medication 12 and 14 mapped probabilities on three numerical fixtures each, while 13 lacked minor severity. The combined system stays withheld. Historical technical statuses describe the original contracts. See [stress and attribution](V5_ATTRIBUTION.md) and [all original results](V5_FINAL_COMPLETION_AUDIT.md).

## New development experiments

[Coronary site holdout](V5_SITE_TRANSFER.md) compared four versus seven features using inner site separation, profile exclusion and tree explanations. Selected sensitivity/specificity by site were .612/.860 Cleveland, .736/.851 Hungarian, .800/.625 Switzerland and .772/.471 VA. None passed all gates.

[Grouped renal/liver stacking](V5_GROUPED_STACK.md) compared logistic and Extra Trees via a logistic meta-model. Renal Brier fell from .13564 to .11185 (paired interval for change -.0366 to -.0119). False negatives increased from 29 to 33 while false positives fell from 24 to six. Liver false negatives went from 68 to 70 and false positives from 40 to 38. Reject both. No new scores for the original artifacts and no independent pass.

The live explanation route now uses complete supported feature contracts and identifies the actual reference-substitution method. Arbitrary partial feature sets cannot select the archived synthetic estimator. The tree Shapley study is offline and uses exposed probes only.

## Explanation coverage

[The exact 28-row inventory](V5_EXPLANATION_COVERAGE.md) distinguishes historical synthetic probes from executable live reference substitution and offline attribution. The frozen model 16 study used 393 exposed images. Maximum reconstruction error was 2e-14. Changing the black reference to the training mean changed the strongest quadrant on 267 images; noise changed it on five. No clinical localization inference. [Aggregate evidence](../ai/evaluation/v5/pixel_explanation.json). Original performance and replacement decisions remain unchanged.

## Further local research

The pinned original 576-profile diabetes development split compared robust logistic regression against median imputation with missingness indicators and elastic-net regularization. Logistic FN 43, FP 111, Brier .15352. Elastic net FN 49, FP 98, Brier .15450. Four convergence warnings. Both original screens passed at point estimates but sensitivity and calibration deteriorated. Reject replacement. See [protocol](V5_DIABETES_MISSINGNESS.md) and aggregate diabetes_missingness.json.

ECG gain from .5 to 2 changed error burden in both directions. Clean 193 FN and 94 FP. At .5 gain 269 FN and 80 FP, at 2 gain 67 FN and 251 FP. Zero masking lead I gave 188 FN and 110 FP. The RTX 4050 produced zero clean CPU/CUDA decision disagreements. See [gain protocol](V5_ECG_GAIN.md) and ecg_gain.json. These are exposed binary research folds.

## Additional measured recovery experiments

Prior-stroke status, 3283 exposed NHANES training profiles with nested grouped folds: ordinary logistic FN 32 / FP 917 / Brier .0337805; calibrated weighted logistic FN 33 / FP 929 / Brier .0337386. Both fail sensitivity/specificity gates. No prospective endpoint or promotion.

Frozen pediatric CNN, 393 exposed images: clean FN 14 / FP 6; resizing to 14 changed 17 decisions (FN 6 / FP 15), resizing to 21 changed 10 (FN 8 / FP 10), left shift changed 15 (FN 7 / FP 14), right shift changed 11 (FN 14 / FP 7). CPU/CUDA clean parity. The separate training-only spatial candidate (4708 training images, two epochs) yielded clean FN 13 / FP 7 and Brier .0357 versus .0368, but failed the perturbation advancement protocol. No replacement. Aggregate receipts: prior_stroke_cost.json, image_resolution.json, cxr_spatial_candidate.json. Original artifact hashes and historical model classifications are retained in model_registry.json; operational classification and explanation coverage are machine-readable for each of the 28 rows.

## Remaining development studies

Prespecified grouped diabetes ablation uses 576 development profiles, identical folds and fold-local selection. All eight features: FN 42, FP 117, AUROC .83269, rank stability .98571. Removed insulin and skin thickness: FN 42, FP 113, AUROC .83468, rank stability .96571. Paired AUROC delta .00199 (95% CI .0000123 to .003990); no independent inference. Both meet historical point screens; no runtime promotion. Development fold permutation Brier effects for insulin and skin thickness approximately .0001 and -.0002; glucose .0765, BMI .0257. See feature_ablation_extension.json. Worst-family simultaneous forecast coverage overall .988/.997/.986/1.000/1.000 at 7/30/60/90/180 days, but family coverage, width and interval-score gates fail. No promotion. See remaining_research.json.

candidate_registry.json indexes 28 historical candidate evidence entries, with parent IDs, known artifact digests and threshold/protocol references. Candidate binaries are never served. In the explicitly supplied local V5 development root two binaries matched, 11 historical candidate binaries were absent from that root, and 15 study records had no binary locator. Those observations do not establish absence elsewhere.

Expanded the explicitly supplied candidate roots and verified seven V1.6.4 and two V5 digests. The seven V1.6.4 estimators passed synthetic class order, input width, threshold and repeated probability checks using NumPy 2.2.3, scikit-learn 1.7.2 and joblib 1.6.0. The HGB candidate could not deserialize in the served NumPy 1.26.4 environment. Four candidate binaries remain absent from the inspected roots and 15 study records lack binary locators.

The strict cycle recovered four V1.7 binaries in the documented research root. Thirteen candidate digests and 11 tabular estimator contracts reproduced from relocated copies. All 28 original digests were checked again. The new horizon-specific calibration failed retained family coverage, width and interval score gates. The delayed-jump family coverage was 1.33%, 0.67% and 0.33% at 60, 90 and 180 days with 100% availability. No promotion.
