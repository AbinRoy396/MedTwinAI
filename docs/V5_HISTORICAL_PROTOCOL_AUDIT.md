# Historical candidate protocol audit (4.2)

The machine-readable [protocol matrix](../ai/evaluation/v5/protocol_matrix.json) reconciles 28 pinned original artifacts, 28 indexed historical candidate entries, 13 verified candidate binary digests and 11 synthetic fitted-contract replays. The other 15 indexed candidate entries have no binary locator in the supplied archive. Sixteen V3.2/V3.3 task receipts were reviewed separately as research studies, without inventing new candidate binaries. All originals retain their existing research and clinical restrictions. This is a historical evidence audit, not a fresh independent evaluation.

The candidate registry previously attributed V1.6.4 binaries to `scripts/v163_candidates.py`, although `scripts/v164.py` trained them. It also placed the V1.7 estimator name in the training-script field. The registry now separates the actual script and estimator, and inherits the documented source hash for the two V1.6.4 balanced variants. The source receipts, feature lists, operating thresholds, cohort sizes and paired protocol checks are asserted by `scripts.v5_protocol_audit`.

Only the V1.6.4 diabetes and liver balanced/unbalanced pairs have matching development cohort, grouped split method, source and operating threshold in the available evidence. Their sensitivity/specificity tradeoffs leave both configurations on the development frontier:

| Paired V1.6.4 task | Base sensitivity / specificity | Balanced sensitivity / specificity | Development conclusion |
| --- | --- | --- | --- |
| Diabetes | 0.587 / 0.896 | 0.697 / 0.768 | Neither dominates both measures |
| Liver | 0.939 / 0.105 | 0.579 / 0.768 | Neither dominates both measures |

These are **development** measurements from historical receipts. A unique strongest candidate cannot be identified from them without a prespecified clinical utility criterion. V1.7 nested grouped evaluations use a different protocol. V2.1 index entries have no binary locator or paired evaluation. V3.1 entries are study-only. V3.2/V3.3 receipts do not add indexed replacement artifacts. V5 candidates have separate development procedures. Their numerical scores are not ranked against the paired V1.6.4 results. Previously rejected entries remain rejected; no verified binary mismatch was observed in the supplied digest audit. Missing binaries and historical training details remain explicit, not reconstructed.

Verification on Windows used tracked aggregate receipts only:

```powershell
$env:PYTHONPATH='backend;.'
.venv/Scripts/python.exe -m scripts.v5_candidate_registry
.venv/Scripts/python.exe -m scripts.v5_protocol_audit
.venv/Scripts/python.exe -m pytest backend/tests/test_v5_protocol_audit.py -q --disable-warnings --tb=short
```

The protocol audit reported 28 originals, 28 candidate entries, 13 verified binary digests and 11 synthetic contracts. The two protocol tests passed with two warnings. No protected dataset or model binary was opened by this audit.
