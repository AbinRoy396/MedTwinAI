# Model card index

| Model | Existing card | Evidence added |
|---|---|---|
| Heart | [Card](../../docs/model_cards/heart_disease.md) | Fixed release replay and exploratory independent site summaries in results/heart.json and results/tabular/heart.json |
| Diabetes | [Card](../../docs/model_cards/diabetes.md) | Fixed release replay and exploratory tabular holdout |
| CKD | [Card](../../docs/model_cards/ckd.md) | Full, restricted, minimal and missingness-only logistic comparisons |
| Liver | [Card](../../docs/model_cards/liver_disease.md) | Fixed release replay and exploratory imputed and class-weighted comparisons |
| Pneumonia | [Card](../../docs/model_cards/pneumonia.md) | Released pixel classifier replay and duplicate screen |
| Stroke | [Card](../../docs/model_cards/stroke_risk.md) | Prior NHANES status task and synthetic demo remain separate |
| Sepsis | [Card](../../docs/model_cards/sepsis.md) | Historical pre-onset study and synthetic demo remain separate |

The experimental estimators are recreated by the runner and their aggregate evidence is versionable. They are not promoted to runtime artifacts. Intended users are researchers working with benchmark or synthetic inputs.
