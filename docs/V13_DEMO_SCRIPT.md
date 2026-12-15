# Academic ECG rehearsal

Follow [setup and verification](V13_ECG_VERIFICATION.md). Build with the local API URL, use a disposable reviewer and confirm only the assigned synthetic patient is visible. Prepare demo.csv and flat.csv using the [guide](V13_ECG_USER_GUIDE.md) and record the current local time. Never show private credentials. Rehearse on a desktop and at 390 px. Use only synthetic files.

## Five minutes

| Time | Action and narration |
|---|---|
| 0–1 min | Sign in, confirm the assigned patient, expand ECG. Explain that this workflow measures a research signal. It cannot diagnose or guide treatment. |
| 1–2 min | Analyze and save the built-in signal. Point to 75 bpm, mean and median RR near 800 ms, and the quality field. The generator spaces beats by 0.8 s. |
| 2–3 min | Choose a two-second window, move the slider with arrow keys, toggle candidate markers. Explain how a missed peak can lengthen RR. The preview omits samples. |
| 3–4 min | Choose CSV, enter lead II, 250 Hz, mV and a past time. Upload demo.csv. Compare variability fields with the shorter recording. Open a previous recording and show the oldest-to-newest trend. |
| 4–5 min | Load flat.csv with the same metadata. Highlight the warning and withheld measurements. Explain that 34/140 eligible AFIB windows were missed and positive training came from one person. Show the withheld classification. |

## Ten minutes

Perform the five-minute sequence and continue.

| Time | Action and narration |
|---|---|
| 5–6 min | Try an invalid CSV containing only sample,value and one row. Show validation and reload history to confirm no new analysis. |
| 6–7 min | Reload at mobile width, reopen the patient history and compare the stored entries. Explain why repeating a successful upload adds another entry. |
| 7–8 min | Show the automated anonymous 401 and cross-reviewer 403 assertions in scripts/verify_live_ecg.py and backend/tests/test_ecg.py. Run the latter in the authenticated disposable session using `& $python -m pytest backend/tests/test_ecg.py -q`. |
| 8–9 min | Show the [held-out error table](V13_ECG_EVALUATION.md). Contrast 31/52 detected AFIB windows on record 210 with 47/48 on 221. Point out four false positives on 219. |
| 9–10 min | Separate peak timing, rate summaries and offline classification. Explain limited device coverage, correlated windows, quality exclusions and why no diagnosis, forecast update or prescription follows. Sign out. |

For the full automated restart and paired WFDB exercise stop both local servers and run `& $python scripts/verify_live_ecg.py --disposable`. It writes new synthetic screenshots. [Desktop](ecg-1280.png) and [mobile](ecg-390.png) captures are available as recorded evidence if the live environment is unavailable.
