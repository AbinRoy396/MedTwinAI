# Medication reference concordance • 15 December 2026

**Research question.** How often do the v1.3 synthetic chart rules and the v1.4 screen return the documented pair result, including when they cannot answer?

The new screen returned the expected result on **24/30 held-out pairs**. Six documented interactions were missed through abstention. A reported 100% precision therefore cannot support using this as a prescribing check.

## Provenance and design

The [original assessment](V14_BASELINE_ASSESSMENT.md) identifies the chart rules evaluated. The runtime source extract was frozen at 3a364e0. The [benchmark](../backend/benchmarks/medication_v14.json) and evaluator were committed at c5a9499 before implementing the new decision path. The unchanged safety_rules.evaluate was executed first. It emits interaction or contraindication flags, with no endpoint-specific negative result. An absence of those flags counts as abstention. No prior model scores or scenario assertions are treated as labels.

The [runtime snapshot](../backend/app/medication_snapshot.json) contains 36 curated pair records from five US labels. The independent scoring file uses six other DailyMed SPL set IDs. No benchmark file is read by the application. Separate source identifiers do not guarantee independent clinical evidence. Products can share studies, wording and ingredient pairs. The same developer selected the examples and implemented the screen. This is a fixed, open, reference-derived challenge with no clinician adjudication, blinding, population sampling or independent patient cohort. It measures lookup coverage and agreement. It cannot estimate real-world safety or transfer to new combinations.

| Split | US label and SPL version | Sections for pairs | Positives | Scoped negatives |
|---|---|---|---:|---:|
| Development | [Amlodipine v1](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9dca041c-d2d3-436d-8d2d-78eb57377a1b) | 7.2, 12.3 | 4 | 4 |
| Development | [Metformin ER v21](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=6d6ee6f8-9650-ff4f-e053-2991aa0acf19) | 7 | 2 | 0 |
| Held out | [Losartan v2](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=266e3e99-9c35-cb88-e063-6394a90a402d) | 7.2, 7.4, 12.3 | 6 | 5 |
| Held out | [Atorvastatin v106](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=694a6a7f-9d46-46b0-9329-ad8c2bd5e403) | 7.1–7.3, 12.3 | 6 | 1 |
| Held out | [Spironolactone v1](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0347c155-4164-46bb-a554-2d5b96489b6f) | 4, 7.1, 7.2, 7.4, 7.5, 7.7 | 6 | 0 |
| Held out | [Clarithromycin ER v3](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=dea5bd78-7f93-4bc4-a2e4-1b021f5fe098) | 4.5, 7, 12.3 | 6 | 0 |

Version 1.0 has 56 cases. Of these, 40 are pair cases (30 positive and ten scoped negative), four condition cases, nine normalization challenges and three brand duplication cases. Development contains 13 cases and held-out contains 43. DDI splits are fixed by anchor source. No fitted preprocessing, random split, trained classifier or tuning occurs. Unordered duplicate pairs and inconsistent source versions fail validation. Unknown and ambiguous names stay in normalization. Input identity is an ingredient, without equivalence between particular formulations.

Include named label warnings, exposure changes, laboratory assay interference and contraindications. For negatives require an explicit study finding restricted to a named endpoint. Examples include warfarin prothrombin time and studies reported in losartan §12.3. No absent pair is labeled negative. A measured exposure change is eligible even when clinical impact remains unclear. Exclude unsupported extrapolations, dosing decisions and general statements without specific partners. Negative study findings cannot rule out other endpoint, dose or patient risks. Contradictory pair entries block the runtime reference. No exhaustive conflict search across all manufacturers was performed.

## Results from both runs

Each matrix uses actual positive then negative rows. Columns are documented interaction, scoped negative, abstention.

| Split and engine | Matrix | Correct / total | Answered |
|---|---|---:|---:|
| Development v1.3 | [[2,0,4],[0,0,4]] | 2/10 | 2 |
| Development v1.4 | [[6,0,0],[0,4,0]] | 10/10 | 10 |
| Held-out v1.3 | [[3,0,21],[0,0,6]] | 3/30 | 3 |
| Held-out v1.4 | [[18,0,6],[0,6,0]] | 24/30 | 24 |

| Held-out metric | v1.3 | v1.4 |
|---|---:|---:|
| All-case accuracy | 10% | 80% |
| Accuracy among answered | 3/3 | 24/24 |
| Positive precision | 3/3 | 18/18 |
| Recall / sensitivity | 12.50% | 75% |
| Specificity including abstentions as unsuccessful | 0/6 | 6/6 |
| Positive F1 | 22.22% | 85.71% |
| Miss rate including abstentions | 21/24 (87.50%) | 6/24 (25%) |
| False positive rate | 0/6 | 0/6 |
| Coverage | 10% | 80% |
| Abstention rate | 90% | 20% |
| Identity or uncertainty status correct | 6/8 | 8/8 |
| Context category correct | 3/3 | 3/3 |
| Duplicate ingredient correct | 2/2 | 2/2 |

All-case accuracy divides correct explicit answers by all labeled pairs. Coverage divides non-abstentions by all pairs. An abstention earns no correct answer. Misses count explicit false negatives plus abstentions on positives. Both systems made zero explicit negative calls on positives. Positive F1 uses these inclusive misses. Specificity requires an explicit negative, so specificity plus false positive rate need not equal one. The old engine's 0/6 specificity reflects six abstentions. The six held-out resolved identity cases include brands, an identifier and generics. The two challenge terms are unlistedxyz and statin. v1.3 missed the numeric ID and ambiguous class status.

Nominal Wilson 95% intervals from the executed scoring script were 3.46–25.62% versus 62.69–90.50% for accuracy, 4.34–31.00% versus 55.10–88.00% for sensitivity and 0–39.03% versus 60.97–100% for specificity. These assume independent cases. Shared labels and deliberate selection limit interpretation. No calibration or clinical probabilities apply.

## Error analysis

| Anchor / class | v1.3 correct | v1.4 correct |
|---|---:|---:|
| Losartan / ARB | 1/11 | 11/11 |
| Atorvastatin / statin | 1/7 | 7/7 |
| Spironolactone / mineralocorticoid antagonist | 1/6 | 6/6 |
| Clarithromycin / macrolide | 0/6 | 0/6 |
| Both ingredients present in development pairs | 0/3 | 3/3 |
| At least one absent from development pairs | 3/27 | 21/27 |

The first four rows partition by source. The last two independently partition by development-set identity exposure. All evaluated names are in the frozen terminology. No novel-drug performance claim follows. Common versus uncommon use is unavailable without a prescribing-frequency denominator. No validated severity strata are available.

Positive category detections (v1.3 to v1.4) were exposure 0 to 5 of 9, muscle 1 to 4 of 4, dual blockade 1 to 2 of 2, toxicity 0 to 2 of 2, contraindication 1 to 1 of 2, and anticoagulation 0 to 0 of 1. Assay interference, marker, metabolic and potassium each rose from 0 to 1 of 1.

The baseline missed DDI-012 through 016, 023 through 027 and 030 through 040. The revised screen missed DDI-035 through 040. The absent clarithromycin edges involve simvastatin, digoxin, tacrolimus, cyclosporine, warfarin and fluconazole in the [held-out label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=dea5bd78-7f93-4bc4-a2e4-1b021f5fe098). This includes a labeled contraindication. Recognizing the ingredient does not establish pair coverage. Keep these cases in the report. Any subsequent expansion needs new independent evaluation cases.

## Reproduce

Use the [verification environment](V14_VERIFICATION.md) from the repository root. The two offline commands print per-case predictions, misses, matrices, denominators and intervals. Evaluation fixes the reference date to 2026-12-15. Application requests use the current date.

~~~powershell
& $python backend/scripts/evaluate_medication_safety.py baseline
& $python backend/scripts/evaluate_medication_safety.py v14
& $python backend/scripts/verify_medication_sources.py
~~~

Only the last command contacts public services. It verified 11 label versions, identities and SHA-256 digests, 27 ingredient mappings and four brand relationships. Labels may be superseded. A future byte mismatch requires archived-version review. The offline benchmark remains pinned.

Sources are factual identifiers, independently paraphrased observations and original synthetic cases. No full labels, licensed third-party ontology exports or patient datasets are redistributed. [RxNorm API terms](https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html) apply to the 07-Dec-2026 terminology extract. [DailyMed](https://dailymed.nlm.nih.gov/dailymed/) supplies label records. This work uses public data from the US National Library of Medicine, NIH, Department of Health and Human Services. NLM bears no responsibility and does not endorse or recommend this product.
