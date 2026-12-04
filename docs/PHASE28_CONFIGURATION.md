# Phase 28 configuration and target safety

The test environment was isolated from the backend's normal Python environment:

- WSL Python 3.12.10: `/usr/local/share/medtwinai-phase19-ocr312/bin/python`.
- PostgreSQL 16.16 disposable database: `medtwin_phase28` on `127.0.0.1:55460`.
- Synthetic test storage and loopback database URLs only.
- Local Tesseract: `/usr/bin/tesseract`, 4.1.1.
- Separate existing Windows ML environment: `D:\MedTwinAI-phase21\venv\Scripts\python.exe`, Python 3.12.10,
  PyTorch 2.12.0+cu132; CUDA availability was true during artifact replay setup.

The grant CLI now requires `--expected-database`, `--schema`, and `--confirm-isolated`; it also verifies the target
is loopback. The grant command was exercised through tests, not run as an operator against a deployment database.

No environment secret, database password, private certificate, or patient data was added to source or documentation.
See [Phase 28 PostgreSQL grants](PHASE28_POSTGRESQL_GRANTS.md) and [GPU environment](PHASE28_INITIAL_AUDIT.md)
for the scoped verification. Phase 28 did not install or update packages.
