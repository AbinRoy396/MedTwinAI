# Phase 9D full-stack synthetic pilot

## Executed backend pilot

The existing opt-in [Phase 8 rehearsal](../backend/tests/test_phase8_synthetic_pilot.py) now uses the versioned schema
and Phase 9C transport adapters. It ran on non-root WSL Ubuntu 26.04, Python 3.13, Bubblewrap 0.11.1 and disposable
loopback PostgreSQL 16. The test used 12 synthetic patients, one authenticated clinician, 13 isolated PDF extractions,
13 committed publications and one correction. The timed workflow took 18.335 seconds on this host. This is a local
observation from one run. The suite, which also included role, document deployment and runtime probes, passed 10
tests, with 0 failures, 0 skips, 6 warnings and 32.97 seconds total. The test harness stopped the disposable server.

The rehearsal verified the clinical migration ledger, authenticated login, synthetic assignments, upload replay,
isolated extraction, clinician review, receipt replay, corrected observations, deterministic reconstruction,
unsupported trend comparisons, unresolved medication identity, missing medication safety context, blocked model
readiness and a clinician-supplied comparison. It verified patient denial, revocation, expiry and unchanged Twin
payloads. The separately tested restricted publisher and projection roles executed actual scoped SQL. The cohort
rehearsal itself used the fixture database identity. The tests did not establish full target-login deployment or
clinical validation. No prediction or medication course mutation occurred.

## Frontend and Docker

The frontend has a workspace session component and calls login, session and logout. It selects patients through
the existing patient list and calls legacy Twin, activity and medication-context/assessment endpoints. Source inspection
found no medical-history panel using the dedicated unified-history route and no wiring for document lifecycle, committed
observation, evidence summary or treatment comparison. It cannot run these new workflows in an end-to-end browser
session. The [frontend handoff](frontend-backend-integration-handoff.md) contains the current API shapes and examples.
No frontend files were changed and no browser test pass is claimed.

Docker was unavailable. Images, target container identities, real TLS and secret provisioning, encryption, and the
intended worker orchestration remain unverified. The WSL rehearsal used existing database and private-file fixture
infrastructure. No production gates were enabled or services made publicly reachable.

## Reproduce

Follow the opt-in [pilot setup](medtwinai-phase-8-synthetic-pilot.md). The disposable schema fixture now runs
migrations 001–008, and teardown only drops its generated schema. Run the existing pilot test with
MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST=1 and the loopback MEDTWIN_DOCUMENT_TEST_DATABASE_URL. No clinical flag
or browser route mount is required. Keep target migrations and deployment subject to explicit approval.
