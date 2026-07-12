"""Settings management endpoints."""

from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional

router = APIRouter(prefix="/api", tags=["settings"])


class SettingsResponse(BaseModel):
    embedding_model: str
    theme: str
    max_depth: int
    batch_size: int
    max_chars: int
    storage_location: str
    indexed_folders: list


class SettingsUpdate(BaseModel):
    embedding_model: Optional[str] = Field(None, description="Embedding model name")
    theme: Optional[str] = Field(None, description="UI theme (light/dark)")
    max_depth: Optional[int] = Field(None, ge=1, le=20, description="Max scan depth")
    batch_size: Optional[int] = Field(None, ge=1, le=256, description="Embedding batch size")
    max_chars: Optional[int] = Field(None, ge=1000, le=1000000, description="Max chars to extract per file")
    storage_location: Optional[str] = Field(None, description="Data storage location")


@router.get("/settings", response_model=SettingsResponse)
async def get_settings():
    """Get current application settings."""
    from powersearch.server import get_state

    state = get_state()
    return SettingsResponse(**state.config.get_all())


@router.put("/settings")
async def update_settings(update: SettingsUpdate):
    """Update application settings. Only provided fields are updated."""
    from powersearch.server import get_state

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

    if update.max_depth is not None:
        state.config.max_depth = update.max_depth
        updated_fields.append("max_depth")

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
