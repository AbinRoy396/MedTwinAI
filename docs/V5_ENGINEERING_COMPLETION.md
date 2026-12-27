# Engineering delta

[Baseline](V41_ENGINEERING.md) 13714e8. 8d7c919 extends persisted simulations without schema changes. b2ab9d3 adds offline eligibility stops. daba6a2 handles worker recursion. 0f71cef records decisions before scoring. 68a5e05 adds startup modes. ed4107c records development comparisons. d864113 verifies aggregates and inventories in CI.

RTX 4050 Laptop peak allocation 76,344,320 bytes. First ECG batch CPU 209.4 ms and CUDA 138.0 ms. No clean decision discrepancies across the tested batches. See [individual measurements](../ai/evaluation/v5/stress.json). Includes cold effects. No throughput guarantee or additional deep training claim.

Open work includes optional environment portability, broader route fault testing, prolonged load and Windows authenticated workspace verification. See [security](V5_SECURITY_AND_RELIABILITY.md), [tests](V5_TEST_RESULTS.md) and [startup](V5_INSTALLATION.md).

## Follow-up at 358648d

The ASGI catalogue benchmark issued 500 requests per concurrency level without model files, using a stub for authentication. At 1, 4 and 8 workers, p95 latency fell from 9.86/38.66/94.44 to 5.20/21.32/42.91 ms. Compare catalogue_load.json and catalogue_cached.json. Single runs include host load effects. Only schema metadata is cached. Native execution stays serialized. Tests exercise lock contention, restart after malformed replies and isolation of returned metadata. See [audit](V5_FINAL_COMPLETION_AUDIT.md).

## Five-batch follow-up

Release adapters check fitted binary labels, numeric thresholds, probability shapes, sums and bounds. The supported public predictors and research worker share distribution validation. Static registry provenance now includes artifact filenames and dataset digests. The original three medication restrictions remain. The twin journal adds authenticated research encounter creation and replay. Portable offline refits preserve old defaults and use exclusive output creation. Full application workflow and source exposure checks still have open criteria in the completion register.
