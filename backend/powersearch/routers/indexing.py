"""Indexing management endpoints."""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List
from pathlib import Path

router = APIRouter(prefix="/api/index", tags=["indexing"])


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


@router.post("/folders")
async def add_folder(request: AddFolderRequest, background_tasks: BackgroundTasks):
    """Add a folder to the index. Indexing runs in the background."""
    from powersearch.server import get_state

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


@router.delete("/folders")
async def remove_folder(request: RemoveFolderRequest, background_tasks: BackgroundTasks):
    """Remove a folder from the index. The rebuild runs in the background."""
    from powersearch.server import get_state

    state = get_state()

    if request.folder_path not in state.config.indexed_folders:
        raise HTTPException(
            status_code=404,
            detail=f"Folder not in index: {request.folder_path}"
        )

    background_tasks.add_task(state.remove_folder, request.folder_path)
    return {"message": f"Folder removal started: {request.folder_path}"}


@router.post("/reindex")
async def reindex(request: ReindexRequest, background_tasks: BackgroundTasks):
    """Re-index a specific folder or all indexed folders."""
    from powersearch.server import get_state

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


@router.get("/status")
async def get_indexing_status():
    """Get the current indexing status and progress."""
    from powersearch.server import get_state

    state = get_state()
    return state.indexing_status.to_dict()


@router.get("/folders", response_model=List[FolderInfo])
async def list_indexed_folders():
    """List all indexed folders."""
    from powersearch.server import get_state

    state = get_state()
    return [
        FolderInfo(path=folder, exists=Path(folder).exists())
        for folder in state.config.indexed_folders
    ]
