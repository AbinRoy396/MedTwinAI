# Phase 28 loopback TLS cleanup verification

This report rechecked the disposable Phase 27 TLS profile; it did not alter Windows certificate stores or network
configuration.

- The recorded Phase 27 CA thumbprint was
  `0C38952A551EB9D2B5790FD2D96555D31B06F6E9`.
- That exact thumbprint was absent from CurrentUser and LocalMachine `Root` and `My` stores.
- No `.key`, `.pfx`, or `.p12` private-key containers remained in `D:\MedTwinAI-phase27`.
- Public certificate files `root.pem`, `root.cer`, and `leaf.pem` remained.
- No listener was present on ports 8443 or 8444.

The disposable profile's CA certificate was recorded as expiring 2026-12-06. These checks do not establish trust,
certificate lifecycle, or listener configuration for any other environment.
