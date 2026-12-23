from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import sessionmaker

from .config import Settings, load_settings
from .db import make_session_factory
from .deps import get_db
from .models import Scan
from .security import LoginRateLimiter
from .routers.auth import router as auth_router
from .routers.health import router as health_router
from .routers.filetypes import router as filetypes_router
from .routers.images import router as images_router
from .routers.scans import router as scans_router
from .routers.recover import router as recover_router

_OVERHEAD = 1 << 20  


def create_app(settings: Settings | None = None,
               session_factory: sessionmaker | None = None) -> FastAPI:
    settings = settings or load_settings()
    session_factory = session_factory or make_session_factory(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        with session_factory() as db:
            stale = db.query(Scan).filter(Scan.status == "running").all()
            for scan in stale:
                scan.status = "failed"
                scan.error = "server restarted"
            db.commit()
        yield

    app = FastAPI(lifespan=lifespan)

    app.state.settings = settings
    app.state.session_factory = session_factory
    app.state.login_limiter = LoginRateLimiter()

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.middleware("http")
    async def upload_size_guard(request: Request, call_next):
        if request.method == "POST" and request.url.path == "/api/v1/images":
            cl = request.headers.get("content-length")
            if cl is not None:
                try:
                    cl_value = int(cl)
                except ValueError:
                    return JSONResponse(
                        status_code=400,
                        content={"detail": "invalid content-length header"},
                    )
                limit = settings.max_upload_bytes + _OVERHEAD
                if cl_value > limit:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "file too large"},
                    )
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.cors_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["*"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request, exc):
        first = exc.errors()[0]
        where = ".".join(str(p) for p in first["loc"] if p != "body")
        return JSONResponse(status_code=422, content={"detail": f"{where}: {first['msg']}"})

    app.include_router(health_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(filetypes_router, prefix="/api/v1")
    app.include_router(images_router, prefix="/api/v1")
    app.include_router(scans_router, prefix="/api/v1")
    app.include_router(recover_router, prefix="/api/v1")

    if settings.static_dir:
        static_root = Path(settings.static_dir).resolve()
        index_html = static_root / "index.html"
        if static_root.is_dir() and index_html.is_file():
            assets_dir = static_root / "assets"
            if assets_dir.is_dir():
                app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

            @app.get("/{full_path:path}", include_in_schema=False)
            def serve_spa(full_path: str):
                if full_path == "api" or full_path.startswith("api/"):
                    raise HTTPException(status_code=404, detail="Not Found")
                if full_path:
                    candidate = (static_root / full_path).resolve()
                    if static_root in candidate.parents and candidate.is_file():
                        return FileResponse(candidate)
                return FileResponse(index_html)

    return app
