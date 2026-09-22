"""Report Pydantic schemas."""
from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ReportCreate(BaseModel):
    """Schema for requesting a new report generation."""
    title: str = Field(..., min_length=1, max_length=255)
    report_type: str = Field(..., pattern="^(pricing|market|competitive|comprehensive)$")
    competitor_ids: list[UUID] = Field(..., min_length=1, max_length=50)
    date_from: date
    date_to: date
    parameters: dict = {}
    force_refresh: bool = False


class ReportSectionResponse(BaseModel):
    """Schema for a report section."""
    id: UUID
    section_type: str
    title: str
    content: Optional[str] = None
    data: dict = {}
    order_index: int

    model_config = ConfigDict(from_attributes=True)


class ReportVersionResponse(BaseModel):
    """Schema for a report version snapshot."""
    id: UUID
    version_number: int
    snapshot: dict
    change_summary: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReportResponse(BaseModel):
    """Schema for a full report response."""
    id: UUID
    title: str
    report_type: str
    status: str
    summary: Optional[str] = None
    competitor_ids: list[UUID]
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    version: int = 1
    error_count: int = 0
    processing_time_ms: Optional[float] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    sections: list[ReportSectionResponse] = []

    model_config = ConfigDict(from_attributes=True)


class ReportListResponse(BaseModel):
    """Paginated list of reports."""
    items: list[ReportResponse]
    total: int
    page: int
    page_size: int


class ReportStatusResponse(BaseModel):
    """Lightweight status poll response."""
    id: UUID
    status: str
    version: int
    error_count: int
    processing_time_ms: Optional[float] = None
    completed_at: Optional[datetime] = None


class ReportCacheInfo(BaseModel):
    """Cache hit/miss metadata."""
    cache_hit: bool
    cache_key: str
    ttl_seconds: Optional[int] = None
