# Coronary site transfer and explanation protocol

The existing development procedure missed sensitivity at Cleveland and Hungary and specificity at Switzerland and VA. Evaluate whether learning fewer site-specific measurement patterns can reduce this variation. This is retrospective analysis on exposed UCI cohorts. No promotion or final confirmation.

Keep the existing seven-field harmonization and site splits. Compare Extra Trees on all seven fields versus age, sex, chest pain and resting blood pressure, dropping cholesterol, fasting blood sugar and resting ECG. Remove training profiles matching the held-out reduced fields for both arms, in outer and inner folds. Profile equality cannot establish patient linkage. Each inner validation fold consists of one remaining site. Select by worst site Brier across inner predictions, then fewer features on ties. Choose a cutoff using the existing worst site class margin rule. Require all historical model 9 gates at every site. No selection based on outer scores.

For each outer fold estimate exact interventional Shapley values on positive class probability across every feature subset using two disjoint seeded training backgrounds of eight records each and the first 24 outer rows. Measure reconstruction error and sensitivity to background choice. Report only aggregates. Marginal replacement can create implausible combinations for correlated inputs. No causal or localization inference.

## Results

The [aggregate record](../ai/evaluation/v5/site_transfer.json) includes error counts, calibration, 500 profile bootstrap intervals and paired AUROC differences. These are exploratory intervals across multiple sites and endpoints. No claim of superiority. Reference shifts changed the largest absolute contribution in 13 of the 96 selected-arm probes. Maximum probability reconstruction error across both arms was 2.23e-16 or less. This checks the decomposition, without establishing medical meaning.

Held site | Selected fields | Training rows excluded | Sensitivity | Specificity | AUROC | Brier | Unmet gates
--- | --- | --- | --- | --- | --- | --- | ---
Cleveland | Seven | 76 | .612 | .860 | .813 | .183 | Sensitivity
Hungarian | Seven | 63 | .736 | .851 | .844 | .169 | Sensitivity
Switzerland | Four | 50 | .800 | .625 | .779 | .131 | Specificity
VA | Seven | 49 | .772 | .471 | .674 | .189 | Specificity and AUROC

Reject the procedure. The additional exclusions change training membership relative to V5. Compare the two arms within this study. The difference between historical V5 and this study cannot be assigned to the learner alone.

From the repository root with the existing tabular environment, supply the folder holding the four cached processed files. Each source is checked against the V3.2 hash. The output path must be new.

~~~powershell
python -m unittest scripts.test_v5_site_transfer
python -m scripts.v5_site_transfer "$env:TEMP/medtwin-eval-sources" --out .\transfer-replay.json
~~~
