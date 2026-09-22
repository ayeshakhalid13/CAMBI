"""Alert and AlertHistory models — change detection and notification."""

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Alert(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Alert configuration — defines what to watch and how to notify."""

    __tablename__ = "alerts"
    __table_args__ = (
        Index("idx_alerts_tenant", "tenant_id"),
        Index("idx_alerts_competitor", "competitor_id"),
    )

    tenant_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    created_by: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    alert_type: Mapped[str] = mapped_column(String(50), nullable=False)
    competitor_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competitors.id")
    )
    conditions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    notification_channels: Mapped[dict] = mapped_column(
        JSON, nullable=False, default=lambda: ["email"]
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_triggered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Relationships
    history: Mapped[list["AlertHistory"]] = relationship(
        back_populates="alert", cascade="all, delete-orphan"
    )


class AlertHistory(UUIDPrimaryKeyMixin, Base):
    """Log of each time an alert was triggered."""

    __tablename__ = "alert_history"
    __table_args__ = (
        Index("idx_alert_history_alert", "alert_id"),
        Index("idx_alert_history_created", "created_at"),
    )

    alert_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("alerts.id"), nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    competitor_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=True))
    trigger_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    notification_status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="pending"
    )
    notified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )

    # Relationships
    alert: Mapped["Alert"] = relationship(back_populates="history")
