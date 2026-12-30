# V4.0 installation

Use Docker Compose, Node 22 and Git on an isolated demonstration workstation. From the repository root create .env only if absent. Choose the same unique local password in POSTGRES_PASSWORD and DATABASE_URL before starting. Keep defaults for authentication.

```powershell
if (!(Test-Path .env)) {Copy-Item .env.example .env}
notepad .env
docker compose up -d --wait db
docker compose run --rm --build --no-deps backend python -m app.migrate
docker compose up --build --wait
```

Open http://localhost:3000 and http://localhost:8000/docs locally. Use synthetic data only. Stop with docker compose down. Keep the volume. [Full project setup](../README.md).
