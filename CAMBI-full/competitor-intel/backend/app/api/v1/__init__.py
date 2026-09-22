from fastapi import APIRouter

from app.api.v1.competitors import router as competitors_router
from app.api.v1.reports import router as reports_router

router = APIRouter()
router.include_router(competitors_router, prefix="/competitors", tags=["competitors"])
router.include_router(reports_router, prefix="/reports", tags=["reports"])
