# Synthetic academic demonstration

Run [setup](V14_VERIFICATION.md) in authenticated PostgreSQL mode. To create a dedicated reviewer for the manual demonstration, use the same PowerShell session. Keep the disposable password private.

~~~powershell
@'
from app import workspace
from app.seed_safety import seed
from secrets import token_hex, token_urlsafe
from getpass import getpass
user, owner = "review-"+token_hex(6), "patient-"+token_hex(6)
password = getpass("Disposable password (16-128 characters) ")
assert 16 <= len(password.strip()) <= 128
workspace.create_account(user, "clinician_reviewer", password)
workspace.create_account(owner, "patient", token_urlsafe(24))
seed(user, owner, "stenosis")
print(user)
'@ | Set-Content -Encoding ascii tmp/safety14-demo.py
& $python tmp/safety14-demo.py
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8373 --no-access-log
~~~

Create the local tmp directory first if absent. In another terminal run `npm.cmd run start --prefix frontend -- -H 127.0.0.1 -p 3373`. Visit [localhost](http://localhost:3373). Stop both servers and dispose of the database and credentials after the demonstration.

## Five minutes

| Minute | Demonstration |
|---|---|
| 0–1 | Sign in with the assigned reviewer, select Synthetic · stenosis and open Medication safety · Evidence review. Confirm the chart date, recorded amlodipine and ingredient identifier. |
| 1–2 | Add simvastatin and digoxin in separate hypothetical entries. Leave optional attributes empty and point out incomplete product identity. Run the screen. |
| 2–3 | Compare the exposure warning and the digoxin study result in [Norvasc §§7.2 and 12.3](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=abd6a2ca-40c2-485c-bc53-db1c652505ed). The latter only concerns the measured endpoint. The third pair has insufficient information. None proves safety. |
| 3–4 | Review the severe aortic stenosis precaution and missing allergy history. Save the preview and reopen the saved result. Confirm the original chart still has one course. |
| 4–5 | Show 24/30 correct with 6 missed positives, all abstentions. Explain why a reference check cannot forecast response. Show anonymous denial from the live script and sign out. |

## Ten minutes

Repeat the first four minutes, then continue.

| Minute | Demonstration |
|---|---|
| 4–5 | Add Norvasc and show possible duplicate ingredient. Change it to statin, then unlistedxyz. Compare ambiguity and unrecognized identity. |
| 5–6 | Switch to a mobile viewport and retrieve the earlier saved screen. Explain the original version and why a later label may differ. |
| 6–7 | Show the API tests for 401, 403, 404, grant revocation and 409 on a changed preview. Never display credentials or identifiers. |
| 7–8 | Run both [offline evaluators](V14_MEDICATION_EVALUATION.md). Contrast the 21 baseline misses with six revised misses. Explain the six negative endpoints and shared source material. |
| 8–9 | Open ECG · Waveform analysis, run the synthetic example and show that rhythm classification remains withheld. No forecast or medication order changed. |
| 9–10 | Discuss limitations and the need for external adjudication. Show the [release audit](V14_VERIFICATION.md), then sign out. |

Automated rehearsal uses `& $python scripts/verify_live_medication.py --disposable` on free ports. It exercises desktop and mobile, including restart, anonymous denial and unchanged ECG behavior.
