# V3.1 imaging research

In the [393-image study](../ai/evaluation/v31/candidates/image.json), duplicates within the development training partition were excluded using the V2.5 procedure. The new rule reflects the central image into a constant two-pixel rim. No unmodified image triggered it. Clean sensitivity stayed .967 with 10 misses and 15 false alarms. Under black borders, accuracy rose from .7634 to .9313. Correctness changed favorably in 76 cases and adversely in 10. The exact paired p-value is 1.05e-13 conditional on independent image units. Subject dependence remains unresolved.

The older masked intervention in the brief had 14 false positives under corruption but 12 misses on clean images. This rule produced 17 under corruption and 10 clean misses. These are different interventions. No protected film was examined. Scanner, site, marker, anatomical coverage and age transfer remain open. CheXpert targets cannot inherit pediatric results.
