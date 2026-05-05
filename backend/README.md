# Backend

FastAPI service for auth, registry objects, batch ingestion, disputes, and resolution.

## Run
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8011
```

## Key env vars
- `ENVIRONMENT=development|staging|production|test`
- `TOKEN_SIGNING_KEY`
- `REGISTRY_AUTHORITY_TOKEN`
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`
- `CORS_ALLOWED_ORIGINS`
- `TRUSTED_HOSTS`
- `EVENT_LOG_PATH`
- `SEED_DEMO_DATA`

## Health
- `GET /health`
