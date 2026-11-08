"""PowerSearch REST API routes."""

from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field

from powersearch.state import get_state

router = APIRouter(prefix="/api")


# Health
@router.get("/health", tags=["health"])
async def health_check():
    """Return server health status."""
    return {"status": "ok"}


# Dashboard
def _format_size(size_bytes: int) -> str:
    """Convert bytes to human-readable format."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


@router.get("/dashboard/stats", tags=["dashboard"])
async def get_dashboard_stats():
    """Return dashboard statistics: file counts, folder counts, DB size, etc."""
    state = get_state()
    stats = state.get_dashboard_stats()

    # Add human-readable size
    stats["database_size"] = _format_size(stats["database_size_bytes"])

    return stats


# Search
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Search query text")
    top_k: int = Field(default=10, ge=1, le=100, description="Number of results to return")
    min_similarity: float = Field(
        default=0.0, ge=0.0, le=1.0,
        description="Minimum similarity score (0.0 to 1.0)"
    )


class SearchResultItem(BaseModel):
    file_path: str
    similarity: float
    similarity_percent: float
    metadata: Dict


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResultItem]
    total_results: int


@router.post("/search", response_model=SearchResponse, tags=["search"])
def search(request: SearchRequest):
    """Perform semantic search across indexed files."""
    state = get_state()

    try:
        results = state.search(request.query, top_k=request.top_k)

        # Apply minimum similarity filter
        if request.min_similarity > 0:
            results = [r for r in results if r["similarity"] >= request.min_similarity]

        return SearchResponse(
            query=request.query,
            results=[SearchResultItem(**r) for r in results],
            total_results=len(results),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


# Indexing
class AddFolderRequest(BaseModel):
    folder_path: str = Field(..., description="Absolute path to folder to index")


class RemoveFolderRequest(BaseModel):
    folder_path: str = Field(..., description="Absolute path to folder to remove")


class ReindexRequest(BaseModel):
    folder_path: str = Field(
        default="",
        description="Specific folder to re-index. Empty string re-indexes all folders."
    )


class FolderInfo(BaseModel):
    path: str
    exists: bool


@router.post("/index/folders", tags=["indexing"])
async def add_folder(request: AddFolderRequest, background_tasks: BackgroundTasks):
    """Add a folder to the index. Indexing runs in the background."""
    state = get_state()

    folder = Path(request.folder_path)
    if not folder.exists():
        raise HTTPException(status_code=400, detail=f"Path does not exist: {request.folder_path}")
    if not folder.is_dir():
        raise HTTPException(status_code=400, detail=f"Path is not a directory: {request.folder_path}")

    if state.indexing_status.is_indexing:
        raise HTTPException(status_code=409, detail="An indexing operation is already in progress")

    background_tasks.add_task(state.index_folder, request.folder_path)

    return {
        "message": f"Indexing started for: {request.folder_path}",
        "folder_path": request.folder_path,
    }


@router.delete("/index/folders", tags=["indexing"])
async def remove_folder(request: RemoveFolderRequest, background_tasks: BackgroundTasks):
    """Remove a folder from the index. The rebuild runs in the background."""
    state = get_state()

    if request.folder_path not in state.config.indexed_folders:
        raise HTTPException(
            status_code=404,
            detail=f"Folder not in index: {request.folder_path}"
        )

    background_tasks.add_task(state.remove_folder, request.folder_path)
    return {"message": f"Folder removal started: {request.folder_path}"}


@router.post("/index/reindex", tags=["indexing"])
async def reindex(request: ReindexRequest, background_tasks: BackgroundTasks):
    """Re-index a specific folder or all indexed folders."""
    state = get_state()

    if state.indexing_status.is_indexing:
        raise HTTPException(status_code=409, detail="An indexing operation is already in progress")

    if request.folder_path:
        folder = Path(request.folder_path)
        if not folder.exists():
            raise HTTPException(status_code=400, detail=f"Path does not exist: {request.folder_path}")
        background_tasks.add_task(state.index_folder, request.folder_path)
        return {"message": f"Re-indexing started for: {request.folder_path}"}
    else:
        # Re-index all folders
        background_tasks.add_task(state.rebuild_index)
        return {"message": "Re-indexing all folders"}


@router.get("/index/status", tags=["indexing"])
async def get_indexing_status():
    """Get the current indexing status and progress."""
    state = get_state()
    return state.indexing_status.to_dict()


@router.get("/index/folders", response_model=List[FolderInfo], tags=["indexing"])
async def list_indexed_folders():
    """List all indexed folders."""
    state = get_state()
    return [
        FolderInfo(path=folder, exists=Path(folder).exists())
        for folder in state.config.indexed_folders
    ]


# Settings
class SettingsResponse(BaseModel):
    embedding_model: str
    theme: str
    batch_size: int
    max_chars: int
    storage_location: str
    indexed_folders: list


class SettingsUpdate(BaseModel):
    embedding_model: Optional[str] = Field(None, description="Embedding model name")
    theme: Optional[str] = Field(None, description="UI theme (light/dark)")
    batch_size: Optional[int] = Field(None, ge=1, le=256, description="Embedding batch size")
    max_chars: Optional[int] = Field(None, ge=1000, le=1000000, description="Max chars to extract per file")
    storage_location: Optional[str] = Field(None, description="Data storage location")


@router.get("/settings", response_model=SettingsResponse, tags=["settings"])
async def get_settings():
    """Get current application settings."""
    state = get_state()
    return SettingsResponse(**state.config.get_all())


@router.put("/settings", tags=["settings"])
async def update_settings(update: SettingsUpdate):
    """Update application settings. Only provided fields are updated."""
    state = get_state()
    updated_fields = []

    if update.embedding_model is not None:
        state.config.embedding_model = update.embedding_model
        # Clear cached model so it reloads with new name
        state.embedding_model = None
        updated_fields.append("embedding_model")

    if update.theme is not None:
        state.config.theme = update.theme
        updated_fields.append("theme")

    if update.batch_size is not None:
        state.config.batch_size = update.batch_size
        updated_fields.append("batch_size")

    if update.max_chars is not None:
        state.config.max_chars = update.max_chars
        updated_fields.append("max_chars")

    if update.storage_location is not None:
        state.config.storage_location = update.storage_location
        updated_fields.append("storage_location")

    state.config.save()

    return {
        "message": "Settings updated",
        "updated_fields": updated_fields,
        "settings": state.config.get_all(),
    }


# Duplicates
class DuplicateScanRequest(BaseModel):
    folder_path: str = Field(..., description="Absolute path to folder to scan for duplicates")


class DuplicateGroupResponse(BaseModel):
    file_hash: str
    file_paths: List[str]
    size_bytes: int
    count: int


class DuplicateScanResponse(BaseModel):
    folder_path: str
    duplicate_groups: List[DuplicateGroupResponse]
    total_groups: int
    total_duplicate_files: int
    total_wasted_bytes: int


@router.post("/duplicates/scan", response_model=DuplicateScanResponse, tags=["duplicates"])
def scan_for_duplicates(request: DuplicateScanRequest):
    """Scan a folder for duplicate files using SHA-256 hashing."""
    state = get_state()

    folder = Path(request.folder_path)
    if not folder.exists():
        raise HTTPException(status_code=400, detail=f"Path does not exist: {request.folder_path}")
    if not folder.is_dir():
        raise HTTPException(status_code=400, detail=f"Path is not a directory: {request.folder_path}")

    try:
        groups = state.find_duplicates(request.folder_path)

        total_duplicates = sum(g["count"] - 1 for g in groups)
        total_wasted = sum(g["size_bytes"] * (g["count"] - 1) for g in groups)

        return DuplicateScanResponse(
            folder_path=request.folder_path,
            duplicate_groups=[DuplicateGroupResponse(**g) for g in groups],
            total_groups=len(groups),
            total_duplicate_files=total_duplicates,
            total_wasted_bytes=total_wasted,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Duplicate scan failed: {str(e)}")
