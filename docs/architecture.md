# EvoX-DDoS architecture

```mermaid
flowchart TD
  A["Audited flow data"] --> B["Training-only preprocessing"]
  B --> C["XGBoost probabilities"]
  B --> D["kNN novelty"]
  C --> E["Conformal prediction sets"]
  C --> F["TreeSHAP explanations"]
  D --> G["Class-specific expected explanations"]
  E --> G
  F --> G
  G --> H["Residual distributions in windows"]
  H --> I["Independent scaling and calibration"]
  D --> I
  E --> I
  I --> J["Risk status and dashboard"]
```

The classifier produces a label per flow. The monitor produces a health status per complete capture-local window. Reference residuals are generated out of sample relative to their fitted expectation regressions. Live scoring never reads ground-truth labels; event evaluation reads labels afterward.

`reference_fit` and `reference_eval` implement a held-out residual reference instead of same-sample residual fitting. Nine monitors use the same window boundaries and common eligible threshold windows. On final test data, every method's availability is reported; paired comparisons use common finite windows.
