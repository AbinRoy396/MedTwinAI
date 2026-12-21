# V3.1 multimodal linkage

The [snapshot function](../backend/app/encounter_evidence.py) requires a trusted authorization callback returning literal true before querying a scoped loader. It validates patient and encounter, chronology and unique source-reference pairs. It returns latest age, availability and withheld counts for eight modalities. Unavailable data stays absent and unaccepted quality cannot set a presence flag.

This is a service boundary. It has no connected clinical crosswalk or live fusion endpoint. Caller authorization, pseudonym reconciliation, per-source semantics and independent longitudinal outcomes remain dependencies. [Synthetic checks](../backend/tests/test_v31.py) exercise denial before read and withheld quality.
