"""Admin model configuration. API keys are not accepted or returned."""

from typing import Any

from fastapi import APIRouter

from app.api.deps import CurrentAppAdmin
from app.core.runtime_config import ModelConfigUpdate, snapshot, update_model_config

router = APIRouter()


@router.get("/model-config")
async def get_model_config(_admin: CurrentAppAdmin) -> dict[str, Any]:
    """Return the current chat and embedding settings."""
    return snapshot()


@router.patch("/model-config")
async def patch_model_config(
    payload: ModelConfigUpdate,
    _admin: CurrentAppAdmin,
) -> dict[str, Any]:
    """Update non-secret model settings. Embedding changes need a restart."""
    return update_model_config(payload)
