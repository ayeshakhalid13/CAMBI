"""Tenant model — multi-tenant isolation root."""

from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.competitor import Competitor
    from app.models.report import Report
    from app.models.alert import Alert
    from app.models.data_source import DataSource


class Tenant(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Tenant represents a customer organization. All customer-facing tables
    reference tenant_id for row-level isolation."""

    __tablename__ = "tenants"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    domain: Mapped[Optional[str]] = mapped_column(String(255))
    plan: Mapped[str] = mapped_column(String(50), nullable=False, default="starter")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active")
    settings: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)

    # Relationships
    users: Mapped[list["User"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    competitors: Mapped[list["Competitor"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    reports: Mapped[list["Report"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
    data_sources: Mapped[list["DataSource"]] = relationship(back_populates="tenant", cascade="all, delete-orphan")
