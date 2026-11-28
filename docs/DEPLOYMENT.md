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
