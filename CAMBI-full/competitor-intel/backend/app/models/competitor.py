"""Competitor data models."""
from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import (
    Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Competitor(Base):
    """Competitor company model."""

    __tablename__ = "competitors"

    name: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    domain: Mapped[Optional[str]] = mapped_column(
        String(255), unique=True, index=True, nullable=True
    )
    industry: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    logo_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    hq_location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    employee_count_range: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    founded_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_analyzed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_by: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    pricing: Mapped[List["CompetitorPricing"]] = relationship(
        "CompetitorPricing",
        back_populates="competitor",
        cascade="all, delete-orphan",
    )
    products: Mapped[List["CompetitorProduct"]] = relationship(
        "CompetitorProduct",
        back_populates="competitor",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_competitors_industry", "industry"),
    )


class CompetitorPricing(Base):
    """Pricing data scraped from a competitor."""

    __tablename__ = "competitor_pricing"

    competitor_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("competitors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    tier: Mapped[str] = mapped_column(String(50), nullable=False)
    price_monthly: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    price_yearly: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    features: Mapped[Optional[dict]] = mapped_column(JSONB, default=list)
    scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    competitor: Mapped["Competitor"] = relationship("Competitor", back_populates="pricing")

    __table_args__ = (
        Index("ix_pricing_competitor_tier", "competitor_id", "tier"),
    )


class CompetitorProduct(Base):
    """Product or feature offering from a competitor."""

    __tablename__ = "competitor_products"

    competitor_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("competitors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    features: Mapped[Optional[dict]] = mapped_column(JSONB, default=list)
    launch_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    competitor: Mapped["Competitor"] = relationship("Competitor", back_populates="products")

    __table_args__ = (
        Index("ix_products_competitor_category", "competitor_id", "category"),
    )
