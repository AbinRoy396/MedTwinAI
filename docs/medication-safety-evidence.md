# Medication safety evidence and limits

The catalog version is recorded with each assessment. The catalog is a small set of prototype rules. Its risk and outcome scores have no validated clinical probability interpretation. A missing alert establishes only that the implemented rules did not produce a finding.

| Rule or source | Reviewed revision | Implemented scope |
| --- | --- | --- |
| Metformin renal contraindication | FDA FORTAMET prescribing information, revision 08/2026, §§2.2 and 4 | The prototype flags documented eGFR below 30 mL/min/1.73 m². Initiation versus continuation, contrast procedures, product-specific instructions, and the full prescribing context require review. [FDA label](https://www.accessdata.fda.gov/drugsatfda_docs/label/2026/021574s032lbl.pdf) |
| Augmentin ingredients | DailyMed set `04a31a42-d79e-bbb4-e063-6394a90a63ee`, accessed 2026-11-30 | The product mapping supports ingredient-name and supported ingredient-rule checks. It does not adjudicate class cross-reactivity or complete combination safety. [DailyMed label](https://dailymed.nlm.nih.gov/dailymed/lookup.cfm?setid=04a31a42-d79e-bbb4-e063-6394a90a63ee) |
| Hepatic cautions and remaining interactions | Local catalog snapshot and medication-rule code | These are prototype examples. Complete primary-source traceability, formulation coverage, evidence adjudication, and a maintained clinical terminology mapping remain outstanding. [Catalog](../ai/drugs/drug_database.py) · [Rules](../ai/medication/medication_module.py) |

Patient-linked checks use documented active medications, conditions, allergies, and measurements. Request-supplied alternatives are excluded from this assessment and conflicting values are reported. The separate `POST /medications/scenario` endpoint accepts hypothetical context without a patient identifier. An approved twin what-if can compare named proposed additions with the chart without writing clinical state.

The measurement checks flag conflicting observations at the latest timestamp and exclude incompatible organ-test units, unusable values, and future dates. The 30-day stale-data flag is a conservative prototype policy. A stale compatible eGFR can still trigger a chart warning. Hepatic grade comes from explicitly documented grade labels. Liver tests are not converted into a Child-Pugh score. Review is needed when chart context is incomplete or contradictory.

The [synthetic evaluation](evaluation_reports/medication_rules.md) measures software conformance. It provides no estimate of safety or clinical sensitivity.

## Academic release rule exclusions

Catalog 1.2.0 disables the legacy atorvastatin broad active-liver-disease, pregnancy, and breastfeeding contraindication entries and the blanket warfarin pregnancy entry. The checked labels distinguish the specific atorvastatin hepatic contraindications from reproductive warnings and describe a possible warfarin exception for some high-risk mechanical heart valves. Patient-linked, hypothetical, and direct contraindication checks report the disabled screening areas. An absent alert still conveys no safety determination. Other local medication rules await the source traceability and independent adjudication described above. [LIPITOR labeling](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a60cc18b-0631-4cf0-b021-9f52224ece65) · [Warfarin labeling](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=21255cd5-3c2e-4574-9620-9347d14256b3)
