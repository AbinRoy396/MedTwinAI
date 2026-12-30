# Supervised academic demonstration

Follow [reproduction](V15_REPRODUCIBILITY.md) through the local migration and production frontend build with authenticated PostgreSQL. Keep clinical data out of this workspace. From the configured terminal, run the following commands and enter a unique disposable password privately.

~~~powershell
& $python scripts/verify_v15.py --disposable --provision-only
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8373 --no-access-log
~~~

In another terminal at the repository root run `npm.cmd run start --prefix frontend -- -H 127.0.0.1 -p 3373`. Open [the local dashboard](http://localhost:3373). Sign in using the printed reviewer name and private password. Select Synthetic · stenosis. The provisioning helper opts only this new fictional chart into the research demonstration.

## Five minutes

| Minute | Presenter action |
|---|---|
| 0–1 | Confirm the assignment and research warning. Locate the research panel alongside the Digital Twin. Explain the distinction between real-data statistical fitting and synthetic scenario inputs. |
| 1–2 | Open Stroke history. Leave the editable example unchanged. Score and save. Read the reported-history target, 46 test positives and 407 false positives. Explain why the result cannot forecast future stroke. |
| 2–3 | Expand the explanation, compare the signed contributions and mark reviewed. Switch to ICU label transition. Point out the six consecutive bins and missing temperature. |
| 3–4 | Score the ICU example. Describe the shifted 12-hour target, seven events, four misses and 237 false alerts. Show the missingness term and review the scenario. |
| 4–5 | Reload and reopen the research timeline. Show the separate medication evidence and ECG panels. No therapy changes or clinical classification follow. Sign out. |

## Ten minutes

Extend the first four minutes.

| Minute | Presenter action |
|---|---|
| 4–5 | Clear the respiration entries. Submit and show insufficient information without a new score. Restore the example. |
| 5–6 | Show the stroke and ICU [evaluation reports](V15_INDEPENDENT_VALIDATION.md). Compare majority accuracy with sensitivity, AP and calibration bins. |
| 6–7 | Open the medication screen and add simvastatin and digoxin to the recorded amlodipine. Review evidence limits. No order is changed. |
| 7–8 | Generate a synthetic ECG and show the withheld rhythm result. Distinguish measurement from prediction. |
| 8–9 | Reload at mobile width and reopen both research scenarios. Compare review timestamps within the existing patient workspace. Show anonymous denial and revoked-permission tests. |
| 9–10 | Discuss retrospective eligibility, unmeasured latency, unknown subject linkage, small event counts and next steps for independent replication. Sign out. |

Stop both servers and dispose of demo credentials and data. For live automated rehearsal on free ports run `& $python scripts/verify_v15.py --disposable`. Screenshots in the [guide](V15_USER_GUIDE.md) are recorded examples.
