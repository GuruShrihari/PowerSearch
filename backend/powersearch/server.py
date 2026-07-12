"""PowerSearch FastAPI server.

Entry point: python -m powersearch.server

Starts a local FastAPI server that serves the REST API for the
PowerSearch desktop application. Binds only to 127.0.0.1 for security.
"""

from contextlib import asynccontextmanager
from typing import Optional
import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from powersearch.config import AppConfig
from powersearch.state import AppState

# ---------------------------------------------------------------------------
#  Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)
logger = logging.getLogger("powersearch.server")

# ---------------------------------------------------------------------------
#  Global state — initialized during lifespan
# ---------------------------------------------------------------------------
_app_state: Optional[AppState] = None


def get_state() -> AppState:
    """Return the global application state. Used by routers."""
    assert _app_state is not None, "Application state not initialized"
    return _app_state


# ---------------------------------------------------------------------------
#  Lifespan
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize application state on startup, cleanup on shutdown."""
    global _app_state

    logger.info("=== PowerSearch server starting ===")
    config = AppConfig()
    _app_state = AppState(config)
    logger.info("Application state initialized")

    yield

    logger.info("=== PowerSearch server shutting down ===")
    _app_state = None


# ---------------------------------------------------------------------------
#  FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="PowerSearch",
    description="Local semantic file search API",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow the Tauri webview (and dev server) to access the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:1420",    # Tauri dev server
        "http://localhost:5173",    # Vite dev server
        "http://127.0.0.1:1420",
        "http://127.0.0.1:5173",
        "tauri://localhost",        # Tauri production
        "https://tauri.localhost",  # Tauri v2 production
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
#  Register routers
# ---------------------------------------------------------------------------
from powersearch.routers.health import router as health_router
from powersearch.routers.search import router as search_router
from powersearch.routers.indexing import router as indexing_router
from powersearch.routers.dashboard import router as dashboard_router
from powersearch.routers.settings import router as settings_router
from powersearch.routers.duplicates import router as duplicates_router

app.include_router(health_router)
app.include_router(search_router)
app.include_router(indexing_router)
app.include_router(dashboard_router)
app.include_router(settings_router)
app.include_router(duplicates_router)


# ---------------------------------------------------------------------------
#  CLI entry point
# ---------------------------------------------------------------------------
def main():
    """Run the server directly via `python -m powersearch.server`."""
    import uvicorn

    port = AppConfig.DEFAULT_PORT
    logger.info(f"Starting PowerSearch server on http://127.0.0.1:{port}")

    uvicorn.run(
        "powersearch.server:app",
        host="127.0.0.1",
        port=port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
