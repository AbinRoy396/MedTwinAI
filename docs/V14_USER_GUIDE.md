# Clinician guide to the medication screen

1. Follow [local setup](V14_VERIFICATION.md). Sign in as an assigned clinician and select the synthetic patient. Expand **Medication safety · Evidence review**.
2. Check the chart date and recorded courses against the intended scenario. This view uses the dated safety chart only. Missing chart data leave current exposure unknown.
3. Choose **Add hypothetical medication**. Enter an exact ingredient, a supported brand or a numeric RxCUI. Optional strength syntax is a positive number, space and mg, mcg or g. Use separate route and form fields. Do not enter patient details. Each added row is hypothetical.
4. Run the screen. Review normalized identities, missing attributes and every pair. A documented interaction links to its US label and section. No documented interaction identified applies only to the checked study endpoint. Missing evidence produces insufficient information. Unknown or ambiguous names require reconciliation. A same-class flag asks for review and does not imply inappropriate prescribing.
5. Review context and uncertainty. A snapshot measurement is historical. Absence of an allergy or condition flag does not establish a negative history. No grade, treatment instruction or outcome prediction is supplied.
6. Choose **Save reviewed analysis**. Reopen it using **Open screen**. Older and newer controls page through history. Editing a draft clears the prior preview. If the chart changes, run again. If access fails, stop and verify assignment. If reference access fails, new screening is unavailable.

[Desktop](medication-1280.png) · [Mobile](medication-390.png) · [Demonstration](V14_DEMO_SCRIPT.md)
