# Evidence recovery decisions

All eight release artifacts remain BLOCKED. No new failure or pass is inferred from missing evidence. The [original evidence search](../v163_full_revalidation/remaining_blockers.md) and [artifact contracts](../v163_full_revalidation/model_inventory.json) remain applicable. The new public cohorts support separate research comparisons.

| Row | Evidence checked and reason for exclusion | Requirement to resume |
|---|---|---|
| 6 ECG | Local train and validation file lists reference high-resolution records. No run manifest links them or valid_ids.json to the serialized checkpoint. Additional PTB-XL subjects were screened against the research models only. | Hash-linked patient exclusions, lead processing and SCP mapping or an external, independently labeled five-output cohort. |
| 7 fusion | The multimodal script subsamples separate sources. Matching positions cannot link people or recording times. | Rebuild on consented ECG, image, tabular and endpoint records with shared patient and encounter keys. Split by person before extraction. |
| 12 ADR | No new adjudicated exposures or matched non-events. Reporting databases alone cannot determine these denominators. | Drug, dose, time, relevant history, follow-up and independently adjudicated event severity including non-events. |
| 13 DDI | The training rules cannot independently adjudicate co-exposures. No separate interaction labels were recovered. | Timed concurrent exposure, clinical adjudication of interaction and severity, verified controls and serious-miss review. |
| 14 medication outcome | A treatment list has no defined response window or exposure trajectory. | Define index treatment, adherence, changes, outcome window, censoring and longitudinal response. Retrain if the endpoint changes. |
| 15 pneumonia | CheXpert images and PneumoniaMNIST lack the matched ten release predictors. | Same-encounter clinical presentation, imaging, lab measurements and adjudicated pneumonia. |
| 17 sepsis | Local sepsis_real.csv is empty. The timed PhysioNet research task has a different contract from the static synthetic release label. | Define landmark, prediction horizon, onset, exclusions and history. Rebuild on patient-linked timed measurements. |
| 18 stroke | Local stroke_real.csv is empty. MCQ160F describes prior diagnosis, without a matching incident outcome or the complete release inputs. | Specify historical status or future risk, index date, follow-up and endpoint, then retrain against a matching cohort. |

No access-controlled dataset was substituted. Recover provenance before replaying row 6. For rows 7 and 12–18, redesign or replacement is appropriate if original inputs and outcomes cannot be linked.
