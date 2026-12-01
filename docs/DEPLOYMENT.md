# Deployment

## Compose services

`docker-compose.yml` (development-like) and `docker-compose.prod.yml` run:

- `db` PostgreSQL 16 (internal network only)
- `redis` (internal network only)
- `backend` Django ASGI (Daphne) or WSGI (Gunicorn) behind Nginx
- `celery` worker
- `celery-beat`
- `frontend` build served by Nginx
- `nginx` public HTTP/HTTPS

PostgreSQL and Redis ports must not be published on the public internet.
The frontend uses the same-origin `/api/v1` path by default outside local
development, which works through the provided Nginx proxy. If the frontend and
API are hosted on separate origins, set `VITE_API_ORIGIN` to the API origin
before building the frontend.

## Render Blueprint

1. Connect the repository to Render and deploy the Blueprint from `render.yaml`.
   It creates Redis, the API, and the static frontend. The API uses an
   ephemeral SQLite file; no separate database service or paid disk is used.
2. Set `FIELD_ENCRYPTION_KEY` on `instapilot-api` to a valid Fernet key. Generate
   one with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`.
   Do not rotate it after Instagram credentials have been saved unless those
   credentials are re-encrypted.
3. Supply the `sync: false` provider secrets in Render. Instagram and Anthropic
   credentials are needed only for those integrations. Configure SMTP
   (`EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`,
   `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL`) on the API
   service to deliver verification and password-reset emails; the default
   console backend does not deliver email externally.
4. Confirm the frontend build uses the API service URL from `VITE_API_ORIGIN`.
   The Blueprint wires this value automatically; if configuring services
   manually, set it to `https://<api-service>.onrender.com` before the frontend
   build. `CORS_ALLOWED_ORIGINS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, and
   `FRONTEND_URL` must match the deployed frontend origin. CORS and CSRF entries
   must be origins only (scheme and hostname), with no trailing slash or path;
   for example, `https://instapilot-nknd.onrender.com`.
5. Wait for the API health check at `https://<api-service>.onrender.com/api/health/`
   to pass, then open the frontend and test signup and sign-in. Migrations,
   static collection, and plan seeding run when the API starts.
6. Configure a custom domain and provider webhooks only after confirming the
   Render service URLs.

The Render SQLite database is configured as
`sqlite:////app/db.sqlite3` in the API container. This does not survive service
replacement or redeployment, so registered accounts and other data can be lost.
Use this only for a temporary demo; use persistent PostgreSQL for real users.
Separate Celery worker and beat services are omitted because they cannot share
this SQLite file. Task `.delay()` calls execute synchronously in the API;
scheduled Celery beat jobs do not run. For full background processing or
horizontal scaling, use PostgreSQL with separate workers instead.

### Render health and static-site troubleshooting

- Confirm Django reports `django.db.backends.sqlite3` and the database path is
  `/app/db.sqlite3`, configured by `DATABASE_URL=sqlite:////app/db.sqlite3`.
- This SQLite file is ephemeral. Do not use it for production accounts or data
  that must survive a Render service replacement or redeployment.
- Do not run separate Celery worker or beat services against SQLite; their
  filesystems are separate from the API container.
- The API service is not the website: `GET /` may return 404 by design. Set the
  Render API service's health check path to `/api/health/`; it should return
  HTTP 200 with `{"status":"ok","service":"instapilot-ai"}`.
- A WhiteNoise warning that `/app/staticfiles/` is missing, followed by 404s
  under `/static/`, means static collection did not run for that deployment.
  Set Render's Docker Command to `sh /app/start.sh` (do not wrap it in another
  quoted shell command). The Blueprint and Dockerfile use this script to run
  migrations, collect static files, seed plans, and start Daphne. Check deploy
  logs for `collectstatic` completing. This does not serve the React site; the
  frontend is a separate Render static-site service.
- If the frontend hostname reports Render `no-server`, verify the static-site
  service exists and is live in the Render dashboard, then use that service's
  assigned URL. Confirm its build succeeds and `VITE_API_ORIGIN` points to the
  API service URL.

## Production checklist

1. Set `DJANGO_DEBUG=false` and a strong `DJANGO_SECRET_KEY`.
2. Set `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS` to the real domain.
3. Provision TLS (Let’s Encrypt / cloud load balancer). Terminate TLS at Nginx or the load balancer.
4. Run `python manage.py migrate` and `python manage.py collectstatic`.
5. Run `python manage.py seed_plans` to create the default plans. The command preserves existing plan edits, so it is safe to rerun during deployment.
6. Configure Meta and Razorpay webhook URLs to HTTPS endpoints.
7. Schedule database backups (`pg_dump`) off-host.
8. Ship logs to a log aggregator; do not log tokens, passwords, or payment secrets.
9. Configure error reporting (Sentry or equivalent) via environment variables when ready.

## HTTPS / domain

Point DNS A/AAAA records to the host. Example Nginx server names are in `nginx/nginx.conf`. Obtain certificates and enable the TLS server block.

## CI/CD (recommended)

On each main-branch push:

1. `backend`: `pip install -r requirements/development.txt && python manage.py test`
2. `frontend`: `npm ci && npm test && npm run build`
3. Build and push images
4. Deploy compose or Kubernetes manifests
5. Run migrations as a release step

A starter GitHub Actions workflow lives at `.github/workflows/ci.yml`.

## Docker production setup

1. Copy `.env.production.example` to `.env.production`.
2. Generate Django and Fernet secrets; replace every `replace-with-` placeholder.
3. Run `docker compose -f docker-compose.prod.yml --env-file .env.production config` to validate configuration.
4. Run `docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build`.
5. Verify `http://<host>/api/health/` and the frontend root.

PostgreSQL and Redis are attached to internal Compose networks. Their ports are not published. Data is persisted in `pgdata` and `redisdata` volumes. Redis requires the password from `REDIS_PASSWORD`.

The backend startup command runs migrations, collects static files, and seeds configurable plans. Celery worker and beat services start automatically.

## TLS

For internet deployment, terminate HTTPS at a load balancer or a reverse proxy with certificates. The included Nginx exposes port 80 and is suitable behind TLS termination. If terminating TLS in Nginx, mount certificates and replace `nginx/nginx.conf` with an HTTPS server block and HTTP-to-HTTPS redirect.

## Database backup

Create scheduled backups with `pg_dump`:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.production exec -T db pg_dump -U instapilot instapilot > backup.sql
```

Store backups outside the Docker host and test restoration regularly.
