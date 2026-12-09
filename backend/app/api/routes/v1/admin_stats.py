"""Admin observability — workspace stats."""

from typing import Any

from fastapi import APIRouter

from app.api.deps import AdminSvc, CurrentAdmin
from app.schemas.admin import AdminStats

router = APIRouter()


@router.get("/stats", response_model=AdminStats)
async def get_admin_stats(
    service: AdminSvc,
    _user: CurrentAdmin,
) -> Any:
    """Aggregate workspace metrics."""
    return await service.workspace_stats()
