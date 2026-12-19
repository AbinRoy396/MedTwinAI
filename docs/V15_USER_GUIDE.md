# Research lab guide

Use only the [dedicated synthetic workspace](V15_DEMO_SCRIPT.md). Sign in as the assigned reviewer, select the fictional chart and open **Research lab · Stroke and sepsis**. Do not enter identifiable or actual patient information.

**Stroke history** estimates a survey response at the time of interview and examination. Age is a whole number from 20 to 80, with 80 indicating the top-coded group. Use the survey sex category. Optional BMI range is 10–100 kg/m². The hypertension history field describes whether the survey respondent reported being told they had high blood pressure. The score cannot forecast future stroke.

**ICU label transition** uses a simulated six-hour landmark. Ages 18–110 are accepted. Hour 1 is the earliest hour. Hour 6 ends at the displayed prediction timestamp. Enter measurements in the displayed units. Software envelopes are pulse 10–300 bpm, oxygen saturation 1–100%, temperature 25–45 °C, systolic blood pressure 25–300 mmHg and respiration 1–100/min. These limits convey no normality judgment. Provide two or more pulse readings and two or more respiration readings. No laboratory or treatment inputs are used. The target is a change in a shifted research label over the next 12 hours. It depends on retrospective eligibility.

For either example choose a past local timestamp. **Score and save scenario** inserts one successful result. Blank optional measurements are omitted from means. A wholly missing feature uses its training median with a missing indicator. Unsupported requests are rejected or withheld. An unavailable artifact never invokes a demo model.

Open **Explain score** to review signed contributions. They are standardized associations, not medical causes. Compare the score and cutoff with the false positives and misses shown for that dataset. A cutoff crossing is not an emergency alert. Choose **Mark scenario reviewed** to acknowledge review. Review has no effect on medication or treatment. History is newest first and remains visible only with active permission.

[Stroke desktop](v15-stroke-1280.png) · [Stroke mobile](v15-stroke-390.png) · [ICU desktop](v15-sepsis-1280.png) · [ICU mobile](v15-sepsis-390.png)
