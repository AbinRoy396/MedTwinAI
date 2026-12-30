# V3.1 medication research

The adapter uses fitted classes when assigning probabilities. It requires the exact expected label set, feature order, unique columns, finite values and normalization. V3.1 further restricts numeric types. Real bundle checks on synthetic vectors retained the historical aligned ADR and outcome mappings and withheld DDI. [Focused tests](../backend/tests/test_v21_medication.py) exercise malformed vectors and the HTTP withholding response.

ADR needs verified drug, dose, event and an exposure denominator. DDI needs graded concurrent exposure including the missing minor class. Response needs indication, index treatment, outcome and follow-up. Rule-based findings remain distinct from model outputs. No combined score released.
