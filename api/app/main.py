import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.sessions import SessionMiddleware

from app import auth
from app.config import get_settings
from app.db import engine
from app.routes import agencies, billing
from app.schema_check import missing_columns

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)

SITE = Path(__file__).resolve().parents[2] / "web" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.connect() as conn:
        missing = await missing_columns(conn)
    if missing:
        # Stops the deploy, so the version that works keeps running.
        message = f"Database is missing columns the admin needs: {', '.join(missing)}"
        log.error(message)
        raise RuntimeError(message)
    yield
    await engine.dispose()


settings = get_settings()
app = FastAPI(
    title="PlotMyWay admin",
    lifespan=lifespan,
    openapi_url="/api/openapi.json" if settings.is_local else None,
    docs_url=None,
    redoc_url=None,
)


@app.middleware("http")
async def protect(request: Request, call_next):
    """Writes need X-Requested-With, which other websites can't send (CSRF). Every page stays
    out of search engines and out of frames."""
    if (
        request.url.path.startswith("/api/")
        and request.method not in ("GET", "HEAD", "OPTIONS")
        and "x-requested-with" not in request.headers
    ):
        response = JSONResponse({"detail": "Missing X-Requested-With header"}, status_code=403)
    else:
        response = await call_next(request)
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    session_cookie="pmw_admin",
    max_age=12 * 3600,
    same_site="lax",
    https_only=not settings.is_local,
)


@app.get("/api/health")
async def health() -> dict[str, bool]:
    return {"ok": True}


for router in (auth.router, agencies.router, billing.router):
    app.include_router(router)


@app.get("/{path:path}", include_in_schema=False)
async def site(path: str) -> FileResponse:
    """The website: its files, and index.html for its own addresses."""
    if path.startswith("api/"):
        raise HTTPException(404, "Not found")
    file = (SITE / path).resolve()
    if path and file.is_relative_to(SITE) and file.is_file():
        return FileResponse(file)
    index = SITE / "index.html"
    if not index.is_file():
        raise HTTPException(404, "The website isn't built. Run npm run build in web/.")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
