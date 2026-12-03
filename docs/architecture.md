# Architecture

## Runtime shape

```mermaid
flowchart LR
  B[Browser: React + TypeScript + Recharts] -->|JSON / multipart| A[FastAPI REST API]
  A --> D[Dataset service: validation / profile / preview]
  A --> M[Scikit-learn pipeline: split / fit / evaluate]
  A --> O[SQLAlchemy ORM]
  O --> S[(SQLite: datasets, experiments, model runs)]
  D --> F[(Persistent CSV uploads)]
  A --> R[JSON report]
  A -->|production static files| B
```

Production is a single Docker service: a Node build stage compiles the Vite app to `backend/frontend_dist`; the Python image serves those files with FastAPI and serves `/api`. Docker Compose mounts `modelbench_data` at the storage directory so both SQLite metadata and CSV uploads survive container replacement.

## Data model

- `datasets`: display name, original basename, generated local path, counts, column profile and creation time.
- `experiments`: dataset foreign key, name, target, test size, random seed, status and timestamps.
- `model_runs`: experiment foreign key, algorithm, JSON metrics, confusion matrix, ROC coordinates, feature importance, training seconds, status and optional error message.

Foreign keys cascade and SQLite foreign-key checks are enabled. Uploaded paths are generated UUID names; the user supplied filename is only retained as display metadata.

## Training flow and leakage control

1. CSV validation precedes metadata creation. An explicit row and column cap bounds work on limited hosts.
2. Rows missing target labels are omitted. The target is label-encoded, and one shared split is prepared for all selected algorithms.
3. Numeric median imputation and scaling, and categorical most-frequent imputation and one-hot encoding, are inside a `ColumnTransformer` in a `Pipeline`. `fit` sees only the training split; evaluation uses held-out rows.
4. A run records standard metrics, fixed-label confusion matrix, probabilities-based ROC data where supported, feature importance for tree estimators and elapsed fit time.
5. Errors mark the experiment failed and are recorded for review.

Synchronous execution makes the first deployment simple, but it is not suitable for long-running or large production workloads. Queue-based execution, cancellation and resource isolation should be added before accepting untrusted high-volume jobs.

## Security / reliability choices

- Extension allowlist, size cap, generated file names, CSV parser only (no code execution), bounded row/column counts.
- CORS origins configured through environment.
- No login is included, so public instances should use host-level access control until multi-user authorization is built.
- Persistent volume is required for database and uploads.
- Use a reverse proxy or managed host TLS for HTTPS.

## Deliberate scope limits

No model binary persistence, authentication, regression, hyperparameter search, background workers or paid APIs. Experiments can be repeated deterministically with the recorded split seed and options; model artifacts are not retained.
