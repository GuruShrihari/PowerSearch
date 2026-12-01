"""PowerSearch FastAPI server.

Entry point: python -m powersearch.server

Starts a local FastAPI server that serves the REST API for the
PowerSearch desktop application. Binds only to 127.0.0.1 for security.
"""

from contextlib import asynccontextmanager
import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from powersearch.config import AppConfig
from powersearch.routes import router as api_router
from powersearch.state import AppState, set_state


#  Logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)
logger = logging.getLogger("powersearch.server")


#  Lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize application state on startup, cleanup on shutdown."""
    logger.info("=== PowerSearch server starting ===")
    set_state(AppState(AppConfig()))
    logger.info("Application state initialized")

    yield

    logger.info("=== PowerSearch server shutting down ===")
    set_state(None)


#  FastAPI app

app = FastAPI(
    title="PowerSearch",
    description="Local semantic file search API",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow the Tauri webview (and dev server) to access the API
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"(https?|tauri)://(localhost|127\.0\.0\.1|tauri\.localhost)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


#  Register routes

app.include_router(api_router)


#  CLI entry point
def main():
    """Run the server directly via `python -m powersearch.server`."""
    import uvicorn

    port = AppConfig.DEFAULT_PORT
    logger.info(f"Starting PowerSearch server on http://127.0.0.1:{port}")

    # Pass the app object directly. A string import target makes Uvicorn import
    # this module a second time, adding startup latency and duplicate state.
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
