# Phase 27 medication workflow

The synthetic clinician recorded historical metformin through `POST /patients/{id}/medical-history/entries` (200). Initially the clinician report included the entry in manual history but its reconciliation timeline was empty. The read adapter now carries clinician-recorded observations with source event ID, authenticated author, dates, dose and explicit correction linkage into reconciliation. Historical entries are labeled historical. An entry marked active without a stable course ID remains uncertain and outside confirmed active safety inputs. The PostgreSQL regression covers correction lineage and this fail-closed behavior. No rule or prescription was changed.

