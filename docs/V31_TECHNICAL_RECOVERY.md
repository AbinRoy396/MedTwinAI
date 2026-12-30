# V3.1 technical recovery

The [synthetic probes](../scripts/v31_probes.py) check hashes through the pinned inventory before deserialization. Each original was called twice on the same synthetic batch. The second call matched within absolute tolerance 1e-10. Neural probes use estimator-space arrays and sigmoid-transformed outputs. Derived features for wrapped estimators bypass upstream acquisition. This check does not validate clinical semantics.

The seven historical interface-only cases also reuse the schema and class checks in v21_probe. Medication 12 and 14 support the corrected fitted-order adapter. Model 13 lacks minor interactions. All three original technical blockers remain. Non-real or boolean probability vectors and ambiguous string or boolean input dtypes now fail closed. See [regressions](../backend/tests/test_v31.py).
