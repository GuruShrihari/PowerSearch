"""Semantic search endpoint."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Optional

router = APIRouter(prefix="/api", tags=["search"])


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


@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """Perform semantic search across indexed files."""
    from powersearch.server import get_state

    state = get_state()

    if state.vector_index is None or state.vector_index.index.ntotal == 0:
        return SearchResponse(
            query=request.query,
            results=[],
            total_results=0,
        )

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
