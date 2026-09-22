"""Report Generation API endpoints."""
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.report import (
    ReportCacheInfo,
    ReportCreate,
    ReportListResponse,
    ReportResponse,
    ReportStatusResponse,
    ReportVersionResponse,
)
from app.services import report_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("", response_model=ReportResponse, status_code=201)
async def create_report(
    payload: ReportCreate,
    db: AsyncSession = Depends(get_db),
) -> ReportResponse:
    """Request a new competitor intelligence report.

    Accepts a list of competitor IDs and a date range.  Generation runs
    asynchronously — poll ``GET /reports/{id}/status`` for completion.

    If a cached result exists for the same parameters and ``force_refresh``
    is false, the cached report is returned immediately.
    """
    try:
        report = await report_service.create_report(
            db,
            title=payload.title,
            report_type=payload.report_type,
            competitor_ids=[UUID(str(c)) for c in payload.competitor_ids],
            date_from=payload.date_from,
            date_to=payload.date_to,
            parameters=payload.parameters,
            force_refresh=payload.force_refresh,
        )
        return ReportResponse.model_validate(report)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("Failed to create report")
        raise HTTPException(status_code=500, detail="Report creation failed")


@router.get("", response_model=ReportListResponse)
async def list_reports(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = Query(None, pattern="^(pending|processing|completed|failed)$"),
    report_type: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
) -> ReportListResponse:
    """List reports with optional filters."""
    reports, total = await report_service.list_reports(
        db, page=page, page_size=page_size, status=status, report_type=report_type
    )
    return ReportListResponse(
        items=[ReportResponse.model_validate(r) for r in reports],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> ReportResponse:
    """Get a full report including all sections."""
    report = await report_service.get_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return ReportResponse.model_validate(report)


@router.get("/{report_id}/status", response_model=ReportStatusResponse)
async def get_report_status(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> ReportStatusResponse:
    """Lightweight status poll for async generation."""
    report = await report_service.get_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return ReportStatusResponse(
        id=report.id,
        status=report.status,
        version=report.version,
        error_count=report.error_count,
        processing_time_ms=report.processing_time_ms,
        completed_at=report.completed_at,
    )


@router.post("/{report_id}/refresh", response_model=ReportStatusResponse)
async def refresh_report(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> ReportStatusResponse:
    """Force-regenerate a report (bypasses cache, increments version)."""
    report = await report_service.get_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status == "processing":
        raise HTTPException(status_code=409, detail="Report is already being generated")

    updated = await report_service.create_report(
        db,
        title=report.title,
        report_type=report.report_type,
        competitor_ids=[UUID(c) for c in report.competitor_ids],
        date_from=report.date_from,
        date_to=report.date_to,
        parameters=report.metadata_ or {},
        force_refresh=True,
    )
    return ReportStatusResponse(
        id=updated.id,
        status=updated.status,
        version=updated.version,
        error_count=updated.error_count,
        processing_time_ms=updated.processing_time_ms,
        completed_at=updated.completed_at,
    )


@router.get("/{report_id}/versions", response_model=list[ReportVersionResponse])
async def list_versions(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> list[ReportVersionResponse]:
    """List all version snapshots for a report."""
    report = await report_service.get_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    versions = await report_service.get_report_versions(db, report_id)
    return [ReportVersionResponse.model_validate(v) for v in versions]


@router.delete("/{report_id}/cache", response_model=ReportCacheInfo)
async def delete_cache(
    report_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> ReportCacheInfo:
    """Invalidate the cached result for a report."""
    report = await report_service.get_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    cache_key = report.cache_key or ""
    deleted = await report_service.invalidate_cache(cache_key)
    return ReportCacheInfo(cache_hit=False, cache_key=cache_key)
