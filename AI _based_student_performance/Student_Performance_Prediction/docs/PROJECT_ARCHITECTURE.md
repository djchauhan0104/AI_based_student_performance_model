# Project architecture

```mermaid
flowchart LR
  Browser[Browser frontend] -->|same-origin JSON| API[FastAPI application]
  API --> Auth[Password hashing and expiring sessions]
  API --> Predictor[Stage-aware prediction service]
  Predictor --> Artifact[Training artifact from model training]
  API --> Persistence[(SQLite local / PostgreSQL hosted)]
  Trainer[Model training CLI] --> UCI[UCI Portuguese course feature subset]
  Trainer --> Compare[Mean baseline, linear regression, random forest, gradient boosting]
  Compare --> Split[Fixed 80/20 holdout + 5-fold CV on training split]
  Split --> Artifact
  Split --> Evaluation[Evaluation JSON and model research page]
```

## Request lifecycle

1. A user registers or signs in. The application stores a salted PBKDF2 password hash, and only the hash of a random, expiring session token is stored.
2. Authenticated prediction/history requests provide the session token in `X-Session-Token`.
3. The prediction request selects the early or late scenario. Late predictions require both prior period grades.
4. The selected regression model predicts the original G3 grade on a 0–20 scale. The interface displays G3 multiplied by five as a percentage and reports both scales.
5. Prediction inputs, stage, model name, and output are stored in the user's history. An authenticated CSV endpoint exports that history.
6. The explanatory what-if values replace one model input at a time with the training-data median, hold all other inputs constant, and report the model-output difference. They are not causal explanations.
7. A separate local-only admin endpoint uses a configured, strong HTTP Basic password, constant-time credential comparison, and a loopback-client check. It returns names/emails and prediction details but never password hashes, salts, or session tokens. Its response is marked `no-store`.

## Reproducible modeling protocol

- Dataset: 649 source rows from UCI's Portuguese course CSV, reduced to five model features and the G3 target.
- Split: 80% training / 20% holdout; `random_state=42`.
- Selection: shuffled 5-fold cross-validation on training data; lowest mean absolute error selects the scenario's model.
- Candidates: mean predictor baseline, linear regression, random forest, gradient boosting.
- Holdout metrics: MAE, RMSE, and R² in original G3 grade points (0–20).
- Global interpretation: permutation importance measured on the held-out split.
