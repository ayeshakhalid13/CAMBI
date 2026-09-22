"""Initial migration - create all tables.

Revision ID: 001_initial
Revises:
Create Date: 2026-06-19
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB


def upgrade() -> None:
    # Users table
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("full_name", sa.String(255), nullable=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("is_superuser", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])

    # Competitors table
    op.create_table(
        "competitors",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), unique=True, nullable=False),
        sa.Column("domain", sa.String(255), unique=True, nullable=True),
        sa.Column("industry", sa.String(255), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("logo_url", sa.String(512), nullable=True),
        sa.Column("hq_location", sa.String(255), nullable=True),
        sa.Column("employee_count_range", sa.String(50), nullable=True),
        sa.Column("founded_year", sa.Integer, nullable=True),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("last_analyzed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index("ix_competitors_name", "competitors", ["name"])
    op.create_index("ix_competitors_domain", "competitors", ["domain"])
    op.create_index("ix_competitors_industry", "competitors", ["industry"])

    # Competitor Pricing table
    op.create_table(
        "competitor_pricing",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("competitor_id", UUID(as_uuid=True), sa.ForeignKey("competitors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_name", sa.String(255), nullable=False),
        sa.Column("tier", sa.String(50), nullable=False),
        sa.Column("price_monthly", sa.Float, nullable=True),
        sa.Column("price_yearly", sa.Float, nullable=True),
        sa.Column("currency", sa.String(3), default="USD"),
        sa.Column("features", JSONB, default=list),
        sa.Column("scraped_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_url", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_pricing_competitor_id", "competitor_pricing", ["competitor_id"])
    op.create_index("ix_pricing_competitor_tier", "competitor_pricing", ["competitor_id", "tier"])

    # Competitor Products table
    op.create_table(
        "competitor_products",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("competitor_id", UUID(as_uuid=True), sa.ForeignKey("competitors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("url", sa.String(512), nullable=True),
        sa.Column("features", JSONB, default=list),
        sa.Column("launch_date", sa.Date, nullable=True),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_products_competitor_id", "competitor_products", ["competitor_id"])
    op.create_index("ix_products_competitor_category", "competitor_products", ["competitor_id", "category"])

    # Reports table
    op.create_table(
        "reports",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("report_type", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), default="pending"),
        sa.Column("summary", sa.Text, nullable=True),
        sa.Column("metadata", JSONB, default=dict),
        sa.Column("competitor_ids", JSONB, default=list),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), onupdate=sa.func.now()),
    )
    op.create_index("ix_reports_status", "reports", ["status"])
    op.create_index("ix_reports_created_by", "reports", ["created_by"])
    op.create_index("ix_reports_report_type", "reports", ["report_type"])

    # Report Sections table
    op.create_table(
        "report_sections",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("report_id", UUID(as_uuid=True), sa.ForeignKey("reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("section_type", sa.String(100), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("content", sa.Text, nullable=True),
        sa.Column("data", JSONB, default=dict),
        sa.Column("order_index", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_report_sections_report_id", "report_sections", ["report_id"])
    op.create_index("ix_report_sections_report_order", "report_sections", ["report_id", "order_index"])


def downgrade() -> None:
    op.drop_table("report_sections")
    op.drop_table("reports")
    op.drop_table("competitor_products")
    op.drop_table("competitor_pricing")
    op.drop_table("competitors")
    op.drop_table("users")
