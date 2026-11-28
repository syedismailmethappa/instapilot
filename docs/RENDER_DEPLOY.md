# Deploying to Render

The repository includes a Render Blueprint at `render.yaml`. It provisions the frontend, Django API, Celery worker, Celery Beat, PostgreSQL, and Redis-compatible Key Value service.

## Deploy

1. Push the repository to GitHub.
2. In Render, choose **New → Blueprint** and connect the InstaPilot repository.
3. Select the branch containing `render.yaml` and review the Blueprint resources. The API, workers, Postgres, and Key Value use paid plans; check Render's current pricing before creating them.
4. Provide the prompted secrets for the Instagram Login App ID/secret, Meta App Secret, webhook verify token, and Anthropic API key. Render generates Django's secret key and the Fernet encryption key.
5. Create the Blueprint and wait for the services to finish their first deploy.

The default public hosts in `render.yaml` use the service names `instapilot-api` and `instapilot-web`. If Render assigns different hosts, update `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, and `INSTAGRAM_REDIRECT_URI` in the API service environment, then redeploy the API. Keep the frontend origin HTTPS.

## Meta settings

In the Meta Developer dashboard, register this exact OAuth redirect URI:

```text
https://instapilot-api.onrender.com/api/v1/instagram/callback/
```

Set the Instagram webhook callback URL to:

```text
https://instapilot-api.onrender.com/api/v1/webhooks/instagram/
```

Use the same value for `INSTAGRAM_WEBHOOK_VERIFY_TOKEN` in Render and Meta. If Render assigns another API host, replace `instapilot-api.onrender.com` in both URLs and in `INSTAGRAM_REDIRECT_URI`.

The Instagram Login credentials belong in `INSTAGRAM_APP_ID` and `INSTAGRAM_APP_SECRET`. `META_APP_SECRET` is used to verify Meta webhook signatures. Never commit actual credentials or copy the local `.env` to GitHub.

## After deployment

- Confirm `https://instapilot-api.onrender.com/api/health/` returns HTTP 200.
- Create an admin account from the Render API service shell with `python manage.py createsuperuser`.
- Configure SMTP if users need to receive verification and password-reset emails; the development console email backend does not deliver email.
- Add and verify a custom domain later by updating the frontend/API origins and Meta callback URLs.

For Meta review requirements, Instagram account eligibility, messaging windows, and OAuth scopes, see `META_INSTAGRAM_SETUP.md`.
