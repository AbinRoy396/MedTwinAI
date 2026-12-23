# Engineering delta

[Baseline](V41_ENGINEERING.md) 13714e8. 8d7c919 extends persisted simulations without schema changes. b2ab9d3 adds offline eligibility stops. daba6a2 handles worker recursion. 0f71cef records decisions before scoring. 68a5e05 adds startup modes. ed4107c records development comparisons. d864113 verifies aggregates and inventories in CI.

RTX 4050 Laptop peak allocation 76,344,320 bytes. First ECG batch CPU 209.4 ms and CUDA 138.0 ms. No clean decision discrepancies across the tested batches. See [individual measurements](../ai/evaluation/v5/stress.json). Includes cold effects. No throughput guarantee or additional deep training claim.

Open work includes optional environment portability, broader route fault testing, prolonged load and Windows authenticated workspace verification. See [security](V5_SECURITY_AND_RELIABILITY.md), [tests](V5_TEST_RESULTS.md) and [startup](V5_INSTALLATION.md).
