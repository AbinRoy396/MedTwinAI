# Model recovery and rejection record

## Binary ECG research candidate

One [candidate](../ai/evaluation/v168/candidate_decision.json) met the existing research screen. No original passed. This is a subject-separated test within PTB-XL and does not demonstrate generalization to another archive or site.

On [192 new people](../ai/evaluation/v168/new_ecg.json), original 26 missed 39 positives with 19 false positives. Its sensitivity was .664 and AUROC .762. The previous experimental comparator missed 18 and raised 23 false positives. The v166 filtered, noise-augmented logistic model at .50 missed 23 with 9 false positives. Its .802 sensitivity failed. None of these test scores entered threshold fitting.

For a separate candidate, refit the same logistic pipeline within five development folds of the original 1,447 subjects. Keep noisy copies with their clean source and predict only clean held-out development rows. Maximize the smaller sensitivity and specificity margin against .85 and .75 with their sum breaking ties. Commit bb5987a locked .34, the original weight digest, selection seed and 256-person panel size before scoring. The new threshold has no runtime effect.

[Confirmation results](../ai/evaluation/v168/confirmation.json) on 144 positives and 112 negatives give 211 correct, 20 missed and 25 false alarms. Accuracy .824 (95% CI .781–.867), sensitivity .861 (.795–.908), specificity .777 (.691–.844), AUROC .878, average precision .908 against prevalence .563 and Brier .146. Among 253 retained, sensitivity .859 and specificity .784. Both clear the fixed point-estimate gates. Lower confidence bounds extend below the floors. No performance estimate after screening is possible on added noise or missing leads because all were withheld. Six motion proxies and 253 drift cases survived screening. Require independently rated signal quality, external replication and prospective review. No clinical approval or five-label inference.

## Four development comparisons

[Candidate artifacts and selection metrics](../ai/evaluation/v168/replacement_experiments.json) are separate from originals. Compared logistic regression, balanced logistic, balanced Extra Trees and histogram boosting. Five grouped folds keep identical profiles together. Use training-fold mean imputation with missing indicators and standardization. Search .01 to .99 on development predictions only. Prioritize all gates, then worst sensitivity/specificity margin, sum and lower Brier. Threshold and learner selection share out-of-fold observations so these scores can be optimistic. Preserve fitted binaries privately.

| Original | Finding | Replacement decision |
|---|---|---|
| 1 | Legacy supervision defect and reversed appetite coding. Corrected input still yields 150 false positives and zero specificity | HGB .23 on 229 development rows clears all numerical floors. Perfect development accuracy needs independent replication and leakage review |
| 4 | Legacy permuted target and 500 false positives, no true negatives | Extra Trees .46 on 576 gives .821 sensitivity and .744 specificity. Obtain keyed Pima-compatible external data |
| 10 and 11 | Permuted legacy target produces 416 misses. Public version misses 43 and has .578 sensitivity | Logistic .65 on 323 gives .702 sensitivity and .611 specificity. Reject, check assay ranges and diagnosis definitions |
| 9 and 19 | Duplicated Cleveland source and preprocessing leakage for 9, whole-table imputation for 19. Both fail site gates | Extra Trees .44, Cleveland development n=303. Swiss specificity .500 and VA .235 despite .821 and .768 accuracy. Reject |

CKD and ILPD exclude both stored public holdouts and Phase22 test profiles. Public loaders preserve missing values and code good appetite as 1. Checkpoint-specific feature order and fitted imputers are used for original site scoring. [Swiss and VA](../ai/evaluation/v168/exposed_sites.json) are exposed stress tests with zero matching feature rows and unknown patient overlap.

## Other failures

* 3. DenseNet121 with sigmoid, RGB 224 and ImageNet normalization, seven checkpoint labels. On 234 CheXpert images from 200 validation subjects, always positive for atelectasis, pleural effusion and pneumonia (154, 167 and 226 false positives). Always negative for cardiomegaly, consolidation, edema and pneumothorax (68, 33, 45 and 8 misses). [Per-label scores](../ai/evaluation/v168/fresh_evaluation_results.json) include undefined precision. Macro AUROC .476. The previous autocontrast test failed. No separate authorized training archive was available. Do not train on these images.
* 20 and 27. Next-12-hour classification has 237 false positives and four misses. Hourly classification has 1,825 false-positive hours, 89 missed positive hours and 221 patients with false alerts. Both miss sensitivity, specificity and AUROC. The [validation threshold search](../ai/evaluation/v168/development_thresholds.json) found no jointly adequate threshold. Hours are correlated and counts do not represent independent alarm episodes.
* 21 and 28. [New survey panel](../ai/evaluation/v168/prior_stroke.json) contains 241 positives among 5,689 examined adults. Model 21 has 2,137 false positives (.608 specificity). Model 28 misses 119 (.506 sensitivity). A balanced logistic replacement selected using only the 2015–16 training partition at .56 misses 62 and raises 1,558 false positives (.743 sensitivity, .714 specificity). Reject. Age strata are included. No incident-risk claims.
* 23 and 25. Specificities .605 and .645 respectively miss .65. Model 23 repeats 56 test profiles. Development-only alternative thresholds .216 and .102 clear sensitivity and specificity on validation rows. Require new patient-linked cohorts before acceptance.

No automatic replacement or production change. Original failure explanations refer to observed mechanisms and [earlier training investigations](V166_MODEL_RECOVERY.md). The data do not establish causal explanations for every error.
