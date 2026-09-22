"""Metric, MetricTimeSeries, UsageTracking models — analytics and usage."""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Metric(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Metric definition — what is being measured."""

    __tablename__ = "metrics"
    __table_args__ = (
        UniqueConstraint("tenant_id", "metric_name", name="uq_metrics_tenant_name"),
        Index("idx_metrics_tenant", "tenant_id"),
    )

    tenant_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False)
    metric_type: Mapped[str] = mapped_column(String(50), nullable=False)  # counter, gauge, histogram
    unit: Mapped[Optional[str]] = mapped_column(String(50))
    description: Mapped[Optional[str]] = mapped_column(Text)


class MetricTimeSeries(UUIDPrimaryKeyMixin, Base):
    """Time-series data point for a metric.
    Partitioned by recorded_at in production (daily partitions via pg_partman)."""

    __tablename__ = "metric_time_series"
    __table_args__ = (
        Index("idx_metric_ts_metric", "metric_id", "recorded_at"),
        Index("idx_metric_ts_tenant", "tenant_id", "recorded_at"),
    )

    metric_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metrics.id"), nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    tags: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )


class UsageTracking(UUIDPrimaryKeyMixin, Base):
    """Tracks API usage and resource consumption per tenant/user.
    Partitioned by created_at in production (monthly via pg_partman)."""

    __tablename__ = "usage_tracking"
    __table_args__ = (
        Index("idx_usage_tenant", "tenant_id", "created_at"),
        Index("idx_usage_action", "tenant_id", "action"),
        Index("idx_usage_user", "user_id", "created_at"),
    )

    tenant_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    user_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[Optional[str]] = mapped_column(String(100))
    resource_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=True))
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSON, default=dict)
    token_count: Mapped[Optional[int]] = mapped_column(Integer)
    cost_cents: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )
