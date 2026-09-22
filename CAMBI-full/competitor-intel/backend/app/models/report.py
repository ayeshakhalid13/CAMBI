"""Report data models."""
from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import Date, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Report(Base):
    """Competitive intelligence report."""

    __tablename__ = "reports"

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    report_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSONB, default=dict
    )
    competitor_ids: Mapped[Optional[list]] = mapped_column(JSONB, default=list)
    date_from: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    date_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    cache_key: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    error_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_by: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    processing_time_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    sections: Mapped[List["ReportSection"]] = relationship(
        "ReportSection",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="ReportSection.order_index",
    )
    versions: Mapped[List["ReportVersion"]] = relationship(
        "ReportVersion",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="ReportVersion.version_number.desc()",
    )

    __table_args__ = (
        Index("ix_reports_status", "status"),
        Index("ix_reports_created_by", "created_by"),
        Index("ix_reports_report_type", "report_type"),
        Index("ix_reports_cache_key", "cache_key"),
        Index("ix_reports_competitor_date", "competitor_ids", "date_from", "date_to"),
    )


class ReportSection(Base):
    """Individual section within a report."""

    __tablename__ = "report_sections"

    report_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("reports.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    section_type: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    data: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)

    report: Mapped["Report"] = relationship("Report", back_populates="sections")

    __table_args__ = (
        Index("ix_report_sections_report_order", "report_id", "order_index"),
    )


class ReportVersion(Base):
    """Version snapshot of a report for change tracking."""

    __tablename__ = "report_versions"

    report_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("reports.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    change_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default="now()", nullable=False
    )

    report: Mapped["Report"] = relationship("Report", back_populates="versions")

    __table_args__ = (
        Index("ix_report_versions_report_version", "report_id", "version_number", unique=True),
    )
