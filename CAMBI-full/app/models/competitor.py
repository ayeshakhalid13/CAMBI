"""Competitor, CompetitorData, CompetitorFeature, CompetitorEmbedding models."""

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.tenant import Tenant
    from app.models.data_source import DataSource


class Competitor(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """A company being tracked by a tenant."""

    __tablename__ = "competitors"
    __table_args__ = (
        Index("idx_competitors_tenant", "tenant_id"),
        Index("idx_competitors_domain", "tenant_id", "domain"),
        Index("idx_competitors_industry", "tenant_id", "industry"),
    )

    tenant_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[Optional[str]] = mapped_column(String(255))
    industry: Mapped[Optional[str]] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active")
    tags: Mapped[Optional[dict]] = mapped_column(JSON, default=list)
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSON, default=dict)

    # Relationships
    tenant: Mapped["Tenant"] = relationship(back_populates="competitors")
    data_records: Mapped[list["CompetitorData"]] = relationship(
        back_populates="competitor", cascade="all, delete-orphan"
    )
    features: Mapped[list["CompetitorFeature"]] = relationship(
        back_populates="competitor", cascade="all, delete-orphan"
    )
    embeddings: Mapped[list["CompetitorEmbedding"]] = relationship(
        back_populates="competitor", cascade="all, delete-orphan"
    )


class CompetitorData(UUIDPrimaryKeyMixin, Base):
    """Latest snapshot of structured data for a competitor (pricing, features, news, etc.)."""

    __tablename__ = "competitor_data"
    __table_args__ = (
        Index("idx_competitor_data_competitor", "competitor_id"),
        Index("idx_competitor_data_type", "competitor_id", "data_type"),
    )

    competitor_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    data_type: Mapped[str] = mapped_column(String(100), nullable=False)
    data: Mapped[dict] = mapped_column(JSON, nullable=False)
    confidence_score: Mapped[Optional[float]] = mapped_column(Float)
    source_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id")
    )
    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )
    valid_to: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )

    # Relationships
    competitor: Mapped["Competitor"] = relationship(back_populates="data_records")


class CompetitorFeature(UUIDPrimaryKeyMixin, Base):
    """Individual feature detected for a competitor."""

    __tablename__ = "competitor_features"
    __table_args__ = (
        Index("idx_competitor_features_competitor", "competitor_id"),
        Index("idx_competitor_features_category", "competitor_id", "feature_category"),
        Index("idx_competitor_features_status", "competitor_id", "status"),
    )

    competitor_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    feature_name: Mapped[str] = mapped_column(String(255), nullable=False)
    feature_category: Mapped[Optional[str]] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[Optional[str]] = mapped_column(String(50))  # available, beta, planned, deprecated
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.utcnow()
    )
    source_url: Mapped[Optional[str]] = mapped_column(String(1000))
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSON, default=dict)

    # Relationships
    competitor: Mapped["Competitor"] = relationship(back_populates="features")


class CompetitorEmbedding(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Vector embedding for a competitor (pgvector)."""

    __tablename__ = "competitor_embeddings"
    __table_args__ = (
        Index("idx_competitor_embeddings_competitor", "competitor_id"),
        Index("idx_competitor_embeddings_type", "competitor_id", "embedding_type"),
    )

    competitor_id: Mapped[str] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False
    )
    tenant_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    embedding_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # Note: pgvector column created via raw SQL in migration, not ORM column type
    embedding_vector: Mapped[Optional[str]] = mapped_column(
        Text, name="embedding"
    )
    content_hash: Mapped[Optional[str]] = mapped_column(String(64))
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSON, default=dict)

    # Relationships
    competitor: Mapped["Competitor"] = relationship(back_populates="embeddings")
