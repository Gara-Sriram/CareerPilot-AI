import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from threading import Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .agents.orchestrator import Workflow
from .core import config
from .core.common import now
from .database.store import Store
from .routes.api import router


def create_app(store=None, secret=None):
    requests = defaultdict(deque)
    limiter = Lock()

    @asynccontextmanager
    async def lifespan(app):
        app.state.store = store or Store(
            config.SQLITE_PATH, config.MONGO_URL, config.MONGO_DB
        )
        storage = app.state.store
        if storage.mongo is not None:
            owners = storage.mongo.agent_runs.distinct(
                "owner", {"data.status": {"$in": ["queued", "running"]}}
            )
        else:
            with storage.connection() as connection:
                owners = [
                    row[0]
                    for row in connection.execute(
                        "SELECT DISTINCT owner FROM records WHERE bucket='agent_runs' AND json_extract(data, '$.status') IN ('queued', 'running')"
                    )
                ]
        for owner in owners:
            for run in storage.list("agent_runs", owner, 10000):
                if run["status"] in {"running", "queued"}:
                    run.update(status="interrupted", finished_at=now())
                    Workflow(storage, owner, run).event(
                        "Master Orchestrator",
                        "interrupted",
                        "The server restarted during this run. Retry to rebuild from stored evidence.",
                    )
        yield
        if store is None and storage.client is not None:
            storage.client.close()

    app = FastAPI(title="CareerPilot AI", version="1.0.0", lifespan=lifespan)
    app.state.secret = secret or config.JWT_SECRET or secrets.token_hex(32)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def protect(request: Request, call_next):
        path = request.url.path
        mutation = request.method in {"POST", "PUT", "PATCH", "DELETE"}
        origin = request.headers.get("origin")
        if mutation and origin and origin not in config.ORIGINS:
            return JSONResponse(
                {"detail": "Request origin is not allowed."}, status_code=403
            )
        if mutation:
            ip = request.client.host if request.client else "unknown"
            group = "auth" if path.startswith("/api/auth/") else "mutation"
            limit = 20 if group == "auth" else 100
            timestamp = time.monotonic()
            with limiter:
                if len(requests) > 5000:
                    for key, queue in list(requests.items()):
                        if queue[-1] < timestamp - 60:
                            del requests[key]
                    if len(requests) > 5000 and (ip, group) not in requests:
                        return JSONResponse(
                            {"detail": "Server is busy. Try again shortly."},
                            status_code=429,
                        )
                bucket = requests[ip, group]
                while bucket and bucket[0] < timestamp - 60:
                    bucket.popleft()
                if len(bucket) >= limit:
                    return JSONResponse(
                        {"detail": "Too many requests. Try again in one minute."},
                        status_code=429,
                    )
                bucket.append(timestamp)
            length = request.headers.get("content-length", "")
            if length.isdigit() and int(length) > 6 * 1024 * 1024:
                return JSONResponse(
                    {"detail": "Request exceeds the upload limit."}, status_code=413
                )

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        if path.startswith("/api/") and "Cache-Control" not in response.headers:
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        errors = [
            {"field": ".".join(map(str, item["loc"])), "message": item["msg"]}
            for item in exc.errors()
        ]
        return JSONResponse(
            {"detail": errors[0]["message"], "errors": errors}, status_code=422
        )

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return JSONResponse(
            {"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers
        )

    @app.exception_handler(Exception)
    async def unexpected_error(request, exc):
        return JSONResponse(
            {"detail": "An unexpected error occurred. Try again."}, status_code=500
        )

    @app.get("/api/health")
    def health():
        return {
            "ok": True,
            "storage": "mongodb" if app.state.store.mongo is not None else "sqlite",
        }

    app.include_router(router)
    return app


app = create_app()
