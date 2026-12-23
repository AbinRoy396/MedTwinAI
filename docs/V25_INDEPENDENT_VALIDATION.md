# Locked evidence gates

Preserve [v167 policy](../scripts/v167_policy.py) for every site and label. [Planning counts](V25_MODEL_RESULTS.md) use ceiling of 1.96 squared times p times (1 minus p) divided by .05 squared at project sensitivity and specificity floors. These are approximate precision targets before clustering, exclusions or multiplicity. Require prospective statistical review. CKD 2/22 need verified kidney status and patient linkage. Diabetes 5 needs equivalent Pima outcome and sample keys. Heart 8 needs compatible disease labels and reconciled site identifiers. Pneumonia 16 needs explicit adjudication and subject-level separation. Liver 24 needs ILPD endpoint and lab equivalence. No cohort cleared all gates.

## Licensee-only analysis

Preserve [pre-outcome protocol](V24_VINDR_VALIDATION.md), [hash lock](../ai/evaluation/v24/transfer_lock.json) and [isolation instructions](V24_DATASET_ACQUISITION.md). Do not run on restricted data through an AI session. Only after external review of access, endpoint, transform, age, view, duplicate flags and patient independence, obtain separately verified frozen score exports. The evaluation adapter computes metrics from those exports. It does not authenticate attestations or run the clinical models.

In the approved private directory, a local reviewer must prepare reviewed.json with lock equal to the frozen JSON, screened count, previous_subjects roster and eligible rows with subject, image, review, reference (pneumonia or verified_absent) and scores keyed 16, 25, cnn. Use canonical globally reconciled keys. Only the reviewer may attest authorization, linkage_verified, reference_verified, transform_verified, duplicate_review and training_exclusion_verified. No missing-label conversion. Run python -m scripts.v25_transfer once from the isolated checkout. Preserve evaluation.started and all failures. Keep aggregates.json private pending small-cell and disclosure review. No automatic acceptance.

Synthetic tests only. No external metrics or eligible additions. Prior 16 numerical PASS and 25 numerical FAIL unchanged.
