# API notes

The full schema is available through FastAPI OpenAPI at `/openapi.json` and interactive Swagger UI at `/docs`.

## Upload

`POST /api/datasets/upload` accepts multipart field `file`, requires `.csv`, enforces configured upload byte limit, and returns dataset identity, profile fields and ten preview rows. CSV has to contain at least two columns and one row; duplicate column names are rejected.

## Experiment

`POST /api/experiments` JSON example:

```json
{"dataset_id":1,"name":"Baseline comparison","target_column":"species","algorithms":["Logistic Regression","Decision Tree","Random Forest"],"test_size":0.2,"random_state":42}
```

Supported algorithms are exactly `Logistic Regression`, `Decision Tree` and `Random Forest`. The response includes run status, scalar metrics, class labels, confusion matrix, optional ROC points, optional top feature importances and training time. Multiclass ROC-AUC is returned only when all classes are present in the test split.

`GET /api/experiments/{id}/compare` returns concise comparison rows. `/report` returns an attachment-friendly JSON result. Missing IDs use HTTP 404; invalid requests and unsupported file formats return standard FastAPI error responses.
