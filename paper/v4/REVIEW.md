# Submission checklist and simulated review

This is an automated internal critique. No independent reviewer has signed off.

* Seven IEEEtran conference pages, 18 bibliography entries. Build from this directory with pdflatex main.tex, bibtex main and two additional pdflatex passes. Keep the checkout layout for earlier figures.
* Source checks included DOI title matching via Crossref and UCI, conference proceedings and public dataset pages. Reconfirm venue formatting, anonymity, reference details, author order and figure permissions before submission.
* For reproducibility see [commands](../../docs/V4_REPRODUCIBILITY.md). Historical findings retain the exposure and split limitations of their source experiments.
* [TRIPOD+AI](https://www.bmj.com/content/385/bmj-2023-078378) informs reporting of exclusions, outcomes and uncertainty. [PROBAST+AI](https://www.bmj.com/content/388/bmj-2024-082505) motivates scrutiny of bias from conditional follow-up and feature timing. [CLAIM](https://doi.org/10.1148/ryai.240300) informs acquisition and transfer checks. No formal compliance rating was assigned.

## Simulated reviewer recommendation

Major revision before submission. The strongest result is the rejection of a better-ranking classifier after counting coverage losses. At the .5 cutoff it missed 61 deaths. The study cannot establish utility under censoring or site transport. Require a sensitivity analysis for informative loss to follow-up, adjudication of patient grouping, external review of the analysis plan and a focused venue-specific contribution. The profile bootstrap omits refit uncertainty. Retain the synthetic forecasts as engineering controls.

## Pending human review

Request separate clinical, statistical and software assessments. Record reviewer role, conflicts, revision, decision, rationale, unresolved issues and date in the authorized review system. Verify labels, preprocessing chronology, human factors, baseline comparisons, reproducibility and custodial controls. No submission or approval is implied.
