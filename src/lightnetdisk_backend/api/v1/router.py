from __future__ import annotations

from fastapi import APIRouter

from lightnetdisk_backend.api.v1.routes.ai import router as ai_router
from lightnetdisk_backend.core.settings import get_settings

router = APIRouter(prefix=get_settings().api_v1_prefix)
router.include_router(ai_router)
