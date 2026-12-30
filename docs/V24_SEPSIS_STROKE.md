# Timing cost

[GRU validation](../ai/evaluation/v24/temporal.json) at .094 and six-hour spacing. One and two consecutive high hours each detected 12 of 15 positive stays. False alerts fell 994 to 891, 1.87 to 1.68 per patient-day. Among the 12 jointly detected, 11 first positive-hour alerts came later, median one hour. Trailing two-hour mean gave 977 false alerts with one delay. Unsuppressed single-hour rule produced 4,305 false alerts. Score-level hourly sensitivity .5145, specificity .6588, AP .0154 and Brier .0227 are distinct from policy performance. Clinical onset lead time unknown. No policy change.

All four [prior stroke models](../ai/evaluation/v24/stroke.json) missed all 119 positives including 32 under 60 at .5. Removing age reduced ROC area .7817 to .6854. Interactions failed to restore sensitivity. Prior age-only and reweighting trials remain rejected. Incident risk requires prospective timestamps.
