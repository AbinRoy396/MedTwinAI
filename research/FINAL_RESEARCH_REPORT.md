# MedTwinAI research upgrade

## Baseline and contribution

Work started at be86efcfb46a8e1a4377e991cd9e7617e97ef4f6 on research/publication-upgrade. The original working changes were preserved. The baseline artifact digests and experiment protocol are in this directory. The application already supports longitudinal observations, bounded medication rules, model governance and synthetic simulation. The new empirical contribution measures how much coverage is lost when withholding a prediction under confidence and input requirements.

## Verified results

| Cohort | Raw error | Selective error | Coverage | Error reduction, absolute / relative |
|---|---:|---:|---:|---:|
| Hungary | 20.55% | 17.97% | 87.67% | 2.58 points / 12.6% |
| Switzerland | 20.83% | 17.53% | 80.83% | 3.31 points / 15.9% |
| VA | 27.64% | 21.77% | 73.87% | 5.87 points / 21.2% |
| Diabetes | 27.60% | 20.00% | 78.13% | 7.60 points / 27.5% |
| CKD | 2.00% | 0.00% | 54.00% | 2.00 points / 100% |
| Liver | 30.07% | 28.07% | 79.72% | 2.00 points / 6.7% |

These reductions compare conditional accepted error with baseline overall error. They coexist with the listed rejections. Three cohorts met the exploratory paired interval and coverage criterion. CKD fell below the minimum coverage. Swiss and liver risk intervals included zero. The diabetes and liver Brier losses increased after calibration. Completeness gating under masking rejected every altered record at 0 to 13.1% coverage.

Fixed-artifact replays reproduced the checked-in heart site AUROCs of .835, .764 and .684, diabetes .824, CKD 1.000, liver .752 and pediatric PneumoniaMNIST .924. CKD fixed replay accuracy was 99%. The new CKD logistic analysis yielded AUROCs of 1.000 with full fields, .930 excluding diagnostic labs, .750 with age and blood pressure, and .856 with missingness only. In image replay, 172 of 624 test images were flagged by a difference-hash screen. Similar images require adjudication.

The medication rerun matched all category expectations in 13 synthetic cases. Simulator MAE was .302 mmHg against its shared synthetic target, compared with 16.087 for persistence. A warm heart prediction took 8.75 ms median and 15.03 ms p95 in-process. Four workers increased per-call latency to 41.4 ms median. No disease-wide accuracy is computed.

## Verification and changes

Windows clean Python 3.12 suite gave 375 passes, 108 skips and 40 warnings before the two new numerical tests, which passed separately. The system Python suite also passed with skips. Frontend type checking passed. The release inventory records hashes and current manifest matches. The code rejects nonfinite tabular values and removes unsupported feature attribution from legacy synthetic predictions. It also exports synthetic evaluations directly to an aggregate JSON file, replays the diabetes release and adds benchmark and figure runners.

The compiled two-page paper and bibliography are under paper. Experimental protocol, phase reports, card updates, leakage and math mapping, security audit and reproduction steps are under research. [Reproduction commands](REPRODUCIBILITY.md) · [Machine-readable results](results) · [Reviewer scores](REVIEWER_ASSESSMENTS.md) · [Submission checklist](SUBMISSION_CHECKLIST.md)

## Publication blockers

Overall readiness is 6/10 in the simulated reviews. Resolve missing source manuscripts and editorial checklist for a comparative revision and supply author and venue information for submission. Clinical or confirmatory claims would require independent patient-disjoint outcomes, prespecified prediction times and subgroup evidence. PostgreSQL, browser, deployment controls, dependency advisories, GPU inference and stronger masking, explanation, and medication adjudication studies remain open.
