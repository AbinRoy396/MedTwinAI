# Evidence workflow

```mermaid
flowchart LR
 A[Access review] --> B[Subject linkage]
 B --> C[Endpoint adjudication]
 C --> D[Freeze and hash]
 D --> E[One evaluation]
 E --> F[Independent review]
```

No new eligible confirmation data. [Original requirements](V24_MODEL_RESULTS.md) remain. [Pneumonia plan](V24_VINDR_VALIDATION.md) stops at linkage and endpoint review. Never count compatibility probes as accuracy.
