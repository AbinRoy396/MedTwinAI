# Source changes from V4.1

Retain [historical inventory](V4_DATASET_REGISTER.md) with all exposures. No new independent sample scored.

* [Z-Alizadeh Sani, UCI 412](https://archive.ics.uci.edu/dataset/412/z%2Balizadeh%2Bsani), CC BY 4.0. Public archive downloaded outside Git. Header and dimension review only. 303 sheet rows, Cath label. Cholesterol and resting ECG contract missing, chest pain mapping and patient exclusions unresolved. See [source receipt](../ai/evaluation/v5/source412.json). Reject silent substitution.
* VinDr-PCXR v1. [Published class counts](https://www.nature.com/articles/s41597-023-02102-5.pdf#page=5) give 89 pneumonia positives against 139 required. Count is a feasibility ceiling for that annotation, not a local census. Freeze and Evaluate stop before dataset reads. Synthetic self-test only. Download left alone.
* Renal, diabetes, liver, prior stroke and four coronary sites reuse development sources. Profile exclusion cannot establish patient identity. Existing GRU, binary ECG and PneumoniaMNIST studies reuse exposed inputs. Only perturbations and synthetic trajectories are new. No permission or endpoint inferred from file availability.
