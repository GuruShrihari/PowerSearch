"""Dashboard statistics endpoint."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["dashboard"])


def _format_size(size_bytes: int) -> str:
    """Convert bytes to human-readable format."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


@router.get("/dashboard/stats")
async def get_dashboard_stats():
    """Return dashboard statistics: file counts, folder counts, DB size, etc."""
    from powersearch.server import get_state

    state = get_state()
    stats = state.get_dashboard_stats()

    # Add human-readable size
    stats["database_size"] = _format_size(stats["database_size_bytes"])

    return stats
