"""Duplicate detection endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List
from pathlib import Path

router = APIRouter(prefix="/api", tags=["duplicates"])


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


@router.post("/duplicates/scan", response_model=DuplicateScanResponse)
async def scan_for_duplicates(request: DuplicateScanRequest):
    """Scan a folder for duplicate files using SHA-256 hashing."""
    from powersearch.server import get_state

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
