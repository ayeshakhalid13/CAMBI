"""Report, ReportSection, ReportEmbedding models — AI-generated intelligence reports."""

from datetime import date, datetime
from typing import Optional

from sqlalchemy import ARRAY, DateTime, Date, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Report(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An AI-generated competitor intelligence report."""

    __tablename__ = "reports"
    __table_args__ = (
        Index("idx_reports_tenant", "tenant_id"),
        Index("idx_reports_created_by", "created_by"),
        Index("idx_reports_status", "tenant_id", "status"),
        Index("idx_reports_created", "tenant_id", "created_at"),
        Index("idx_reports_type", "tenant_id", "report_type"),
    )

    tenant_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    created_by: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    report_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="competitor_analysis"
    )
    competitor_ids: Mapped[list] = mapped_column(
        ARRAY(UUID(as_uuid=True)), nullable=False, default=list
    )
    date_from: Mapped[Optional[date]] = mapped_column(Date)
    date_to: Mapped[Optional[date]] = mapped_column(Date)
    parameters: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    result_summary: Mapped[Optional[dict]] = mapped_column(JSON)
    file_url: Mapped[Optional[str]] = mapped_column(String(1000))
    token_count: Mapped[Optional[int]] = mapped_column(Integer)
    cost_cents: Mapped[Optional[int]] = mapped_column(Integer)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    creator: Mapped["User"] = relationship(back_populates="reports")
    sections: Mapped[list["ReportSection"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )
    embeddings: Mapped[list["ReportEmbedding"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )


class ReportSection(UUIDPrimaryKeyMixin, Base):
    """A section within a generated report."""

    __tablename__ = "report_sections"
    __table_args__ = (
        Index("idx_report_sections_report", "report_id"),
        Index("idx_report_sections_type", "report_id", "section_type"),
    )

    report_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    section_type: Mapped[str] = mapped_column(String(100), nullable=False)
    competitor_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competitors.id")
    )
    content: Mapped[dict] = mapped_column(JSON, nullable=False)
    confidence_score: Mapped[Optional[float]] = mapped_column(Float)
    agent_model: Mapped[Optional[str]] = mapped_column(String(100))
    token_count: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )

    # Relationships
    report: Mapped["Report"] = relationship(back_populates="sections")


class ReportEmbedding(UUIDPrimaryKeyMixin, Base):
    """Vector embedding for report content (pgvector)."""

    __tablename__ = "report_embeddings"
    __table_args__ = (
        Index("idx_report_embeddings_report", "report_id"),
    )

    report_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reports.id"), nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    section_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("report_sections.id")
    )
    # Note: pgvector column created via raw SQL in migration
    embedding_vector: Mapped[Optional[str]] = mapped_column(
        Text, name="embedding"
    )
    content_text: Mapped[Optional[str]] = mapped_column(Text)
    content_hash: Mapped[Optional[str]] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )

    # Relationships
    report: Mapped["Report"] = relationship(back_populates="embeddings")
