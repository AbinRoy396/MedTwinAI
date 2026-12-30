# Snapshot provenance

```mermaid
flowchart LR
 A[Patient authorization] --> B[Identity and cutoff]
 B --> C[Measured history]
 B --> D[Chart categories]
 C --> E[Trend simulation]
 C --> F[Versioned source counts]
 D --> F
 F --> G[Research dashboard]
 E --> G
```

chart/1 records distinct UTC measurement days and counts medication and prediction events in the saved 30-entry window. No doses inferred. Missing ECG and image linkage explicitly unverified. Earlier snapshots show unknown counts. No new fusion, clinical decisions or joint uncertainty.
