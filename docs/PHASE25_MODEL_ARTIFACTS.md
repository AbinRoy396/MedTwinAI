# Phase 25 artifacts

The following artifacts were saved outside Git and loaded in new processes using the existing byte-integrity verifier before joblib deserialization.

| Local path under D:/MedTwinAI-phase25 | SHA-256 | Verified replay |
| --- | --- | --- |
| artifacts/sepsis/sepsis_research_v1.joblib | `f2864d6444255b7196709e445881b2a3893e39e4bdb65b0030c20bfacf151f` | All 12,615 held-out hours, absolute tolerance 1e-12 |
| artifacts/stroke_status/stroke_status_research_v1.joblib | `16c02cb8eabf376e45b0a5e941818dc2cb8ce57273c742ebe30b1125668234cd` | All 785 held-out respondents, absolute tolerance 1e-12 |

Both artifacts store task version, feature order and frozen validation threshold along with the fitted pipeline. Reproduction inputs and expected scores are stored locally beside each artifact in `replay.npz`. Do not publish these arrays or split manifests. The metrics JSON contains configuration, seed, results and SHA-256 for replay arrays. Source/split manifests are in the private workspace. The active release manifest and five previous checkpoints were untouched. No future-risk checkpoint exists. Re-run verification with the respective module and `--verify-sha256` plus the recorded artifact checksum from this table. Treat registry hashes as release identity, never as permission to load arbitrary serialized user content.
