# Phase 24 research inference boundary

No Phase 24 research inference endpoint was added. The new metadata catalogue must not be interpreted as a callable
model registration. The checkpoints remain outside Git and outside the active model registry and release manifest.
No app route reads `MEDTWIN_RESEARCH_ARTIFACT_ROOT`; no joblib or PyTorch deserialization is performed by the new
catalogue code.

The existing isolated heart benchmark service is a separate, test-mounted capability. Its exact seven-feature
contract, patient authorization, transaction audit, and retrospective angiographic target are defined by
[heart_benchmark_routes.py](../backend/app/heart_benchmark_routes.py). It is not part of the ordinary app OpenAPI.
It must not be substituted for an ECG model or general heart-disease prediction.

Safe future inference would require explicit backend-owner approval, a separately gated route, authenticated and
authorized research access, strict feature/modality contracts, integrity verification before deserialization,
audit behavior, and explicit unavailable/missing-input errors. It must not mutate patient records or permit clinical
decision use. Until those conditions are implemented and reviewed, frontend state is **unavailable**.
