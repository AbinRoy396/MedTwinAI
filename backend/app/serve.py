"""Container entry point for the local API."""

import os

import uvicorn


if __name__ == "__main__":
    if os.getenv("MEDTWIN_STORAGE", "postgres") == "postgres":
        from app.postgres_store import migrate

        migrate()
    host = "0.0.0.0" if os.getenv("MEDTWIN_CONTAINER_BIND") == "1" else "127.0.0.1"
    uvicorn.run("app.main:app", host=host, port=8000, proxy_headers=False)
