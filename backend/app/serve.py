"""Container entry point for the local API."""

import os

import uvicorn


if __name__ == "__main__":
    if os.getenv("MEDTWIN_STORAGE") == "postgres":
        from app.postgres_store import migrate

        migrate()
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)
