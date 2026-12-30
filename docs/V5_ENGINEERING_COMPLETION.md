# Engineering delta

[Baseline](V41_ENGINEERING.md) 13714e8. 8d7c919 extends persisted simulations without schema changes. b2ab9d3 adds offline eligibility stops. daba6a2 handles worker recursion. 0f71cef records decisions before scoring. 68a5e05 adds startup modes. ed4107c records development comparisons. d864113 verifies aggregates and inventories in CI.

RTX 4050 Laptop peak allocation 76,344,320 bytes. First ECG batch CPU 209.4 ms and CUDA 138.0 ms. No clean decision discrepancies across the tested batches. See [individual measurements](../ai/evaluation/v5/stress.json). Includes cold effects. No throughput guarantee or additional deep training claim.

Open work includes optional environment portability, broader route fault testing, prolonged load and Windows authenticated workspace verification. See [security](V5_SECURITY_AND_RELIABILITY.md), [tests](V5_TEST_RESULTS.md) and [startup](V5_INSTALLATION.md).

## Follow-up at 358648d

The ASGI catalogue benchmark issued 500 requests per concurrency level without model files, using a stub for authentication. At 1, 4 and 8 workers, p95 latency fell from 9.86/38.66/94.44 to 5.20/21.32/42.91 ms. Compare catalogue_load.json and catalogue_cached.json. Single runs include host load effects. Only schema metadata is cached. Native execution stays serialized. Tests exercise lock contention, restart after malformed replies and isolation of returned metadata. See [audit](V5_FINAL_COMPLETION_AUDIT.md).

## Five-batch follow-up

Release adapters check fitted binary labels, numeric thresholds, probability shapes, sums and bounds. The supported public predictors and research worker share distribution validation. Static registry provenance now includes artifact filenames and dataset digests. The original three medication restrictions remain. The twin journal adds authenticated research encounter creation and replay. Portable offline refits preserve old defaults and use exclusive output creation. Full application workflow and source exposure checks still have open criteria in the completion register.

## Lazy adapter and strict input recovery

The seven served disease adapters initialize on first request and serialize work per adapter with a lock. Initialization failures do not poison the cache. No patient results are stored by the adapter. Model availability errors are sanitized. Strict numeric schemas reject booleans and strings. The custom model route rejects duplicate JSON fields and nonfinite literals before validation.

The [synthetic CPU benchmark](../ai/evaluation/v5/lazy_benchmark.json) recorded 7,735 ms eager initialization versus 0.045 ms lazy wrapper construction in one run. The eager arm includes first imports. First inference took 30.5 ms eager and 87.2 ms lazy. Eight-worker throughput was 68.5 and 97.2 requests/s respectively, with p95 latency 190.8 and 298.8 ms. Serialization adds queueing, and tracemalloc only measures Python allocations. This benchmark does not establish authenticated network or database performance. No new GPU measurements were needed for these CPU adapters.

## Batch and registry integration

All 28 original artifact interfaces were replayed on synthetic arrays with historical aggregate agreement, including the three blocked medication models at the estimator level. Original technical statuses are unchanged. Served model bytes are revalidated before use and cached model objects dropped when unavailable. Catalog availability is displayed in the prediction panel, and known unavailable controls are disabled. The five public explanation interfaces include the pediatric image benchmark.

The vectorized batch adapter validates up to 64 inputs and compares synthetic outputs against scalar results. At 64 cases the measured throughput was 21.89 scalar versus 1185.20 batch cases/s, including checksum guards. The benchmark was in-process and used a single heart model. Process peak resident memory was 276,762,624 bytes after the 64-case batch. No confidential results cached. The GPU ECG gain run took .538 seconds for the measured perturbation loops, peak allocation 45,577,728 bytes.

The latest combined CI coverage is collected from separate isolated synthetic test groups. No Docker installation was available locally. See [test methodology](V5_TEST_RESULTS.md).

## Remaining-priority recovery

Seven of seven served demonstration adapters now support bounded vectorized batches and explicit reference explanations. Original ECG, release medical imaging and fusion remain withheld, including the legacy routes when optional dependencies load. Grouped development splits validate class presence, subject disjointness, and exact out-of-fold coverage. Patient-scoped encounter evidence supports revision replay and missing-modality display. Admission is bounded to eight active or queued requests per adapter and lock waiting to five seconds; clients receive a retryable busy response. For 64 synthetic requests at 1/4/8 workers all were accepted; at 16 workers 8 succeeded and 56 received immediate busy responses. Accepted p95 latency was approximately 57/560/963/428 ms respectively. The last value is conditional on admission, not a speedup. See queue_benchmark.json.

The five visible web prediction panels now display a reference explanation on demand for the exact latest submitted input. The browser checks model identity, version and artifact digest shape and refuses unsupported responses. Explanation state is ephemeral and patient/condition scoped. The two synthetic-only APIs remain available via their original contracts.

Fresh digest verification now uses the single verified read and a content-keyed cache for parsing the manifest and registry. The optimized synthetic in-process queue measured p95 at 75.1/560.3/1408.8 ms for 1/4/8 workers, against 99.7/803.1/2471.1 ms immediately before optimization. The pre-cycle reference was 57.3/559.7/963.3 ms. All 64 requests finished at those loads. At 16 workers, eight were admitted and 56 returned busy. Peak resident memory was approximately 278 MB. The separate runtime receipt from the concurrent build/browser run reflects resource contention.

Matched alternating eight-worker benchmark median p50/p95/p99 was 158/399/577 ms for separate preprocessing and 89/168/178 ms for combined preprocessing. Throughput rose from 48.86 to 86.15 requests/s with zero rejected requests across those runs and 60 synthetic reference profiles matching. The first comparison had lower throughput and a worse combined tail. Receipts retain both runs. File reads use the open file size with the existing size limit and SHA-256 verification.
