# V3.1 sepsis stroke

The [new two-hour trailing mean](../ai/evaluation/v31/candidates/sepsis.json) preserved the first hour and reset at stay boundaries. Both rules used threshold .094 and six-hour spacing over 12,757 observed hours. False alerts per patient-day fell from 1.870 to 1.838. Paired stay bootstrap 95% change interval was -0.0593 to -0.0056. Of 15 positive stays the same 12 were detected. One detection moved earlier, one later and ten stayed unchanged. The historical persistence rule avoided more alerts but delayed eleven detections. No claim about time before clinical onset is possible.

On 3,283 development observations, nested stroke-history cutoffs recovered 82 of 119 positives but introduced 1,019 false alarms. No prospective interpretation. [Cycle L](V31_INDEPENDENT_VALIDATION.md) evaluated frozen originals only. Incident events, index dates and verified longitudinal censoring remain missing.
