"""Add report fields for generation API.

Revision ID: 002_report_fields
Revises: 001_initial
Create Date: 2026-06-20
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB


def upgrade() -> None:
    # Add new columns to reports table
    op.add_column("reports", sa.Column("date_from", sa.Date, nullable=True))
    op.add_column("reports", sa.Column("date_to", sa.Date, nullable=True))
    op.add_column("reports", sa.Column("version", sa.Integer, server_default="1", nullable=False))
    op.add_column("reports", sa.Column("cache_key", sa.String(256), nullable=True))
    op.add_column("reports", sa.Column("error_count", sa.Integer, server_default="0", nullable=False))
    op.add_column("reports", sa.Column("processing_time_ms", sa.Float, nullable=True))
    op.add_column("reports", sa.Column("started_at", sa.DateTime(timezone=True), nullable=True))

    # Indexes
    op.create_index("ix_reports_cache_key", "reports", ["cache_key"])
    op.create_index("ix_reports_competitor_date", "reports", ["competitor_ids", "date_from", "date_to"])

    # Report versions table
    op.create_table(
        "report_versions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("report_id", UUID(as_uuid=True), sa.ForeignKey("reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer, nullable=False),
        sa.Column("snapshot", JSONB, nullable=False),
        sa.Column("change_summary", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_report_versions_report_id", "report_versions", ["report_id"])
    op.create_index(
        "ix_report_versions_report_version",
        "report_versions",
        ["report_id", "version_number"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_table("report_versions")
    op.drop_index("ix_reports_competitor_date", "reports")
    op.drop_index("ix_reports_cache_key", "reports")
    op.drop_column("reports", "started_at")
    op.drop_column("reports", "processing_time_ms")
    op.drop_column("reports", "error_count")
    op.drop_column("reports", "cache_key")
    op.drop_column("reports", "version")
    op.drop_column("reports", "date_to")
    op.drop_column("reports", "date_from")
