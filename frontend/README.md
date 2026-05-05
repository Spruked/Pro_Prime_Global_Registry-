# Frontend

React + Vite operator/admin/public registry UI.

## Run
```bash
npm install
npm run dev
```

## Build
```bash
npm run build
```

## Runtime API base
- Uses `VITE_API_BASE_URL` when provided.
- Defaults to `/api`.

Examples:
- Dev (Vite proxy): `/api -> http://127.0.0.1:8011`
- Docker/Nginx: `/api -> backend:8011`

## Routes
- `/` public verification
- `/login` operator login
- `/dashboard` operator panel
- `/admin-login` admin login
- `/admin` admin panel
