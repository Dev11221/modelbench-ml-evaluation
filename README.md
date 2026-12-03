# ModelBench

**Train. Evaluate. Compare. Understand.** ModelBench is an open-source classification experimentation workspace for CSV data. Upload a dataset, inspect its profile, choose a target and compare Logistic Regression, Decision Tree and Random Forest in one reproducible run.

## Features

- CSV upload validation (25 MB default), safe generated storage names, preview and data profiling (types, missing values, unique values, duplicates).
- Binary and multiclass classification with numeric median imputation, categorical mode imputation, one-hot encoding and numeric standardization, all fit within the training pipeline.
- Shared train/test split and random seed for chosen models; stratification when class counts allow it.
- Accuracy, macro and weighted precision/recall/F1, confusion matrices, ROC-AUC when supported, training time and tree feature importance.
- SQLite experiment history, model comparisons and downloadable JSON report endpoint.
- Responsive React + TypeScript + Tailwind light interface, FastAPI REST API and Docker Compose persistent volume.
- Two synthetic sample datasets for binary and multiclass demos.

## Screenshots

<table>
  <tr>
    <td><img src="docs/screenshots/overview.png" alt="ModelBench overview" width="480"></td>
    <td><img src="docs/screenshots/datasets.png" alt="Dataset library" width="480"></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/new-experiment.png" alt="New experiment setup" width="480"></td>
    <td><img src="docs/screenshots/history.png" alt="Experiment history" width="480"></td>
  </tr>
</table>

## Run with Docker

Requirements: Docker Engine/Desktop with Compose. From this folder:

```bash
docker compose up --build
```

Open [http://localhost:8000](http://localhost:8000). API documentation is at [http://localhost:8000/docs](http://localhost:8000/docs). Uploaded files and SQLite data live in the `modelbench_data` Docker volume. To reset local data, stop the stack and remove that volume (`docker compose down -v`).

## Run locally

Requirements: Python 3.11+ (3.12 recommended), Node.js 20+ and npm.

Backend (from repository root):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

The development UI runs at http://localhost:5173 and proxies `/api` to http://localhost:8000.

## Example datasets

Both sample files contain fictional, synthetically generated values:

- `sample-data/iris-like.csv`: 180 rows and three classes. Use `species` as the target.
- `sample-data/customer-churn-like.csv`: 240 rows and a binary label, with numeric and categorical features. Use `churn` as the target.

## API outline

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/health` | Liveness check |
| POST | `/api/datasets/upload` | Upload and profile CSV |
| GET | `/api/datasets` | Dataset list |
| GET | `/api/datasets/{id}` | Dataset metadata |
| GET | `/api/datasets/{id}/preview` | Profile and first ten rows |
| DELETE | `/api/datasets/{id}` | Delete dataset and related history |
| POST | `/api/experiments` | Train selected classifiers synchronously |
| GET | `/api/experiments` | Recent experiment history |
| GET | `/api/experiments/{id}` | Results and details |
| GET | `/api/experiments/{id}/compare` | Model comparison data |
| GET | `/api/experiments/{id}/report` | Downloadable JSON report |

OpenAPI / Swagger docs are generated at `/docs`.

## Tests and build

```bash
cd backend
pip install -r requirements.txt
pytest -q
cd ../frontend
npm ci
npm test
npm run build
```

GitHub Actions runs the backend tests and frontend test/build on pushes and pull requests.

## Deployment

The included Docker image serves the UI and API from one service. Deploy the image to any Docker-compatible host that supports a persistent disk/volume. Mount that disk at `/app/backend/storage`, expose port `8000`, set `DATA_DIR=/app/backend/storage`, and set `CORS_ORIGINS` to the public origin. Configure HTTPS at the host or reverse proxy. SQLite and uploaded CSVs must use persistent storage. This project is intended for local and portfolio demos; it has no authentication or multi-user isolation, so do not expose a public instance containing private datasets.

## Design and limits

See [docs/architecture.md](docs/architecture.md) and [docs/api.md](docs/api.md). Experiments run synchronously and are intended for modest learning datasets; current guardrails limit uploads to 25 MB, CSVs to 100,000 rows and 250 columns, and targets to 50 classes. Persisted model binaries, regression, background jobs and paid APIs are outside the current scope.

## License

MIT. See [LICENSE](LICENSE).
