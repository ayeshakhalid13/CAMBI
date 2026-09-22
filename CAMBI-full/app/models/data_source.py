"""DataSource, ScrapeJob, ScrapeResult models — scraping infrastructure."""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class DataSource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An external data source (API, RSS feed, website) owned by a tenant."""

    __tablename__ = "data_sources"
    __table_args__ = (
        Index("idx_data_sources_tenant", "tenant_id"),
        Index("idx_data_sources_status", "tenant_id", "status"),
    )

    tenant_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)  # api, rss, website, social
    url: Mapped[Optional[str]] = mapped_column(String(1000))
    config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    schedule: Mapped[Optional[str]] = mapped_column(String(100))  # cron expression
    priority: Mapped[int] = mapped_column(Integer, default=5)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active")
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    jobs: Mapped[list["ScrapeJob"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class ScrapeJob(UUIDPrimaryKeyMixin, Base):
    """Tracks an individual scraping execution run."""

    __tablename__ = "scrape_jobs"
    __table_args__ = (
        Index("idx_scrape_jobs_source", "source_id"),
        Index("idx_scrape_jobs_status", "status"),
        Index("idx_scrape_jobs_created", "created_at"),
    )

    tenant_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    source_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id"), nullable=False
    )
    competitor_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competitors.id")
    )
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )

    # Relationships
    source: Mapped["DataSource"] = relationship(back_populates="jobs")
    results: Mapped[list["ScrapeResult"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class ScrapeResult(UUIDPrimaryKeyMixin, Base):
    """Raw or normalized data from a single scrape execution.
    Table is partitioned by scraped_at in production (via pg_partman)."""

    __tablename__ = "scrape_results"
    __table_args__ = (
        Index("idx_scrape_results_job", "job_id"),
        Index("idx_scrape_results_competitor", "competitor_id"),
        Index("idx_scrape_results_hash", "data_hash"),
        Index("idx_scrape_results_status", "status"),
    )

    job_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("scrape_jobs.id"), nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    competitor_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=True))
    source_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    raw_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    normalized_data: Mapped[Optional[dict]] = mapped_column(JSON)
    data_hash: Mapped[Optional[str]] = mapped_column(String(64))  # SHA-256 for dedup
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="raw")
    scraped_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )

    # Relationships
    job: Mapped["ScrapeJob"] = relationship(back_populates="results")
