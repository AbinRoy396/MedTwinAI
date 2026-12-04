# Phase 27 browser authentication

Playwright submitted the actual login form for the administrator, each clinician and the researcher. It observed a secure, HttpOnly, SameSite=Strict session cookie without printing the cookie value. A clinician reloaded the page and selected the assigned patient without signing in again. `GET /auth/session` returned the clinician identity. Logout returned 200 and brought back the login form. The old-cookie replay and wrong-origin outcomes are recorded in [security results](PHASE27_SECURITY_TEST_RESULTS.md).

