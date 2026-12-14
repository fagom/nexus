"""The Nexus HTTP app: /api routes plus the built web app."""

from __future__ import annotations

import logging
import mimetypes
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import Engine

from nexus import tracing
from nexus.api import account, code, interviews, labs, learn, plan
from nexus.api.auth import auth_from_settings, auth_router, require_session
from nexus.db import get_engine, psycopg_dsn
from nexus.runner import Runner
from nexus.settings import ROOT, get_settings

mimetypes.add_type("text/javascript", ".js")
log = logging.getLogger("nexus")


def create_app(engine: Engine | None = None, *, auth="settings", checkpointer=None, runner: Runner | None = None) -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        pool = None
        if app.state.checkpointer is None:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
            from psycopg.rows import dict_row
            from psycopg_pool import AsyncConnectionPool

            pool = AsyncConnectionPool(psycopg_dsn(settings.database_url), max_size=4, open=False,
                                       kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row})
            await pool.open()
            saver = AsyncPostgresSaver(pool)
            await saver.setup()
            app.state.checkpointer = saver
        yield
        if pool is not None:
            await pool.close()

    app = FastAPI(title="Nexus", version=(ROOT / "VERSION").read_text().strip(), lifespan=lifespan)
    app.state.engine = engine or get_engine()
    app.state.auth = auth_from_settings(settings, app.state.engine) if auth == "settings" else auth
    app.state.checkpointer = checkpointer
    app.state.runner = runner or Runner()
    app.middleware("http")(require_session)

    @app.get("/api/health")
    def health():
        return {"ok": True}

    app.include_router(auth_router(), prefix="/api")
    tracing.setup()
    for r in (learn.router, code.router, labs.router, interviews.router, plan.router, account.router):
        app.include_router(r, prefix="/api")

    @app.exception_handler(404)
    async def _nf(request, exc):
        if request.url.path.startswith("/api/"):
            detail = getattr(exc, "detail", "Not found")
            return JSONResponse(status_code=404, content={"error": detail})
        return _index()

    dist = settings.web_dist

    def _index():
        index = dist / "index.html"
        if index.exists():
            return FileResponse(index)
        return JSONResponse({"error": "The web app is not built. Run ./nexus start (or pnpm build in apps/web)."},
                            status_code=503)

    if (dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        f = dist / path
        if path and f.is_file() and dist in f.resolve().parents:
            return FileResponse(f)
        return _index()

    return app


app = create_app()
