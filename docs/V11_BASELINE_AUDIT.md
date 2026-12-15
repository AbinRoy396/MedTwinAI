# v1.1 repository audit

The implementation began at be86efc on research/publication-upgrade with existing research, model, dashboard, tests, migration and medication edits. The release recheck found a clean 1913326 on that branch, main at be86efc and draft PR #1 at dfc408c targeting development. Work continued on assistant/v11-verification-hardening. PR changes covered CI, Docker script packaging and three review documents.

The pre-expansion Windows baseline passed 531 backend tests with 26 skips, 87 authenticated checks and the Next.js build. The pre-release working tree then passed 590 with 27 skips. These counts describe different configurations. No research data, weights or prior findings were replaced.

## Implementation checklist

- Preserve the Next.js App Router session and role dashboards and the FastAPI workspace middleware.
- Check PostgreSQL migrations 013 and 014, evidence snapshot compatibility and review history.
- Exercise authenticated grants in CI, including revocation while reading.
- Pin all ten product identifiers and test every declared strength.
- Check live prediction history, release filtering, denial, expiry and restart.
- Document actual results and distinguish academic verification from clinical adjudication.

See [release verification](V11_VERIFICATION.md) and [security audit](V11_SECURITY_AUDIT.md).
