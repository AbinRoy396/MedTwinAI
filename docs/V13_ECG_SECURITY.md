# ECG security and data handling

Use synthetic records on a dedicated authenticated PostgreSQL instance. Keep demonstration servers on loopback. Do not upload identifiable clinical data to the demo.

## Trust boundaries

- The experimental routes deny access with authentication disabled. A reviewer needs a patient assignment. Doctors need an active records:read grant and clinical_records:amend for writes. Recheck session and grant during writes. Patient and analysis identifiers must match for detail and classification reads. The UI clears stale data on patient changes or denied history access.
- The request cap is 8 MiB. Strict base64 is bounded at 2,000,000 characters. The waveform limit is 1,500,000 bytes. The header limit is 4,096 characters with a 4,096-byte UI limit. Reject extra fields, missing samples, unsupported channels, invalid numeric values, mismatched metadata and invalid checksums. Header names never trigger filesystem or network access. Offline dataset fetching is separate.
- Treat the preview as sensitive waveform data. Extrema and peak samples may preserve every sample in short inputs. Original upload containers and full headers are discarded after processing. Results remain in PostgreSQL with the patient until deletion cascades. Database backups require separate retention controls. Application access is limited to SELECT and INSERT on the analysis table.
- Use no-store responses. Keep access logs, request bodies, browser traces and credentials out of shared artifacts. Review audit events through authorized workflows. Secure production transport, backups, rate limits, identity management, privacy review and retention policy require deployment-specific verification.

## Regression checks

The API accepts JSON with encoded samples. Browser file extensions and operating-system MIME labels are untrusted. There is no multipart MIME allowlist. The decoder enforces the selected byte structure and metadata. Raw binary WFDB has no reliable magic signature. The checksum catches some accidental corruption and supplies no authentication. A valid repeated upload creates a separate analysis. Check history after a connection failure before retrying. Reapply workspace grants after migrating a restricted deployment.

Run the [verification suite](V13_ECG_VERIFICATION.md), especially test_ecg.py and test_v11_grants.py. Exercise malformed uploads, unassigned users, revoked access, another patient's analysis ID and denied browser history. A successful parsing or quality check cannot establish signal provenance or exclude deliberate manipulation.
