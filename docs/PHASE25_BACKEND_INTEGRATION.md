# Phase 25 backend integration

The existing validated Phase 24 research catalogue now has two additional metadata-only artifact entries. Both have `inference_enabled=false` and `clinical_ready=false`. Catalogue entries preserve the original release registry separation and supply exact artifact hashes, dataset, narrow outcome, holdout size and study limitations. The blocked longitudinal task is listed separately under `unavailable_tasks`. It has no hash or metrics.

No endpoints, migrations, authorization changes or patient-linked inference were added. The release sepsis and stroke demos retain their original status and implementations. Clinical inference gates and patient records are outside the offline runner. The future stroke identifier is distinct from the survey status classifier. The report and unrelated models keep their existing contracts.

The current grading and leakage constraints make an HTTP inference endpoint inappropriate. Its design would require a governed versioned task, approved model and authenticated scope, validated modality/time/units, an explicit feature flag and permission to expose results. The offline version provides no predictions from live patient data.
