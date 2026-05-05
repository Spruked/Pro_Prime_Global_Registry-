# Pro Prime Global Registry

Production-ready monorepo for the Pro Prime Global Registry platform.

## What is in this repo
- `backend/` FastAPI authority, ingestion, registry, dispute, and resolution APIs
- `frontend/` React + Vite app served by Nginx in production
- `docker-compose.yml` production container orchestration
- `.env.example` secure runtime configuration template

## Security + Runtime Notes
- Production boot is blocked when default admin/authority/token secrets are still in use.
- CORS and trusted hosts are environment-controlled.
- Backend event data persists to disk (`EVENT_LOG_PATH`) and survives container restarts.
- Demo seed records are disabled in production by default (`SEED_DEMO_DATA=false`).

## Local dev (without Docker)
### Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8011
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Production with Docker
1. Create your production env file:
```bash
cd /home/bryan/PRO_PRIME_GLOBAL_REGISTRY
cp .env.example .env
```

2. Edit `.env` and set **real secrets** (required):
- `TOKEN_SIGNING_KEY`
- `REGISTRY_AUTHORITY_TOKEN`
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`
- `CORS_ALLOWED_ORIGINS`
- `TRUSTED_HOSTS`

3. Build and run:
```bash
docker compose up -d --build
```

Default host port is `15000` (for Cloudflare Tunnel targeting).
If you need to change it, run:
```bash
FRONTEND_PORT=8088 docker compose up -d --build
```

4. Verify health:
```bash
curl http://127.0.0.1:15000/health
curl http://127.0.0.1:15000/api/health
```

## Deploy as certsig.com
1. Point DNS A/AAAA records for `certsig.com` (and optionally `www.certsig.com`) to this server.
2. Ensure ports `80` and/or `443` are open on your host/firewall.
3. In Cloudflare Zero Trust Tunnel, set the service target to `http://localhost:15000`.
4. Run this stack and place TLS in front of it (Cloudflare, load balancer, or reverse proxy).
5. Set these in `.env` before launch:
```bash
ENVIRONMENT=production
FRONTEND_PORT=15000
CORS_ALLOWED_ORIGINS=https://certsig.com,https://www.certsig.com
TRUSTED_HOSTS=certsig.com,www.certsig.com,localhost,127.0.0.1
SEED_DEMO_DATA=false
```

## API shape
The frontend calls backend through `/api/*` and Nginx rewrites to backend routes:
- `/api/auth/*`
- `/api/batch/*`
- `/api/registry/*`
- `/api/dispute/*`
- `/api/resolve/*`
- `/api/health`
