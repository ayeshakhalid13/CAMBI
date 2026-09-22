"""Initial schema — all core tables

Revision ID: 001
Revises:
Create Date: 2026-06-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSON, UUID, ARRAY

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- Enable pgvector extension ---
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # --- Tenants ---
    op.create_table(
        "tenants",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(100), unique=True, nullable=False),
        sa.Column("domain", sa.String(255)),
        sa.Column("plan", sa.String(50), nullable=False, server_default="starter"),
        sa.Column("status", sa.String(50), nullable=False, server_default="active"),
        sa.Column("settings", JSON, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
    )
    op.create_index("idx_tenants_slug", "tenants", ["slug"])
    op.create_index("idx_tenants_status", "tenants", ["status"], postgresql_where=sa.text("deleted_at IS NULL"))

    # --- Users ---
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255)),
        sa.Column("role", sa.String(50), nullable=False, server_default="viewer"),
        sa.Column("avatar_url", sa.String(500)),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
        sa.Column("email_verified_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),
    )
    op.create_index("idx_users_tenant", "users", ["tenant_id"])
    op.create_index("idx_users_email", "users", ["email"])
    op.create_index("idx_users_role", "users", ["tenant_id", "role"])

    # --- Teams ---
    op.create_table(
        "teams",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_teams_tenant", "teams", ["tenant_id"])

    # --- Team Members ---
    op.create_table(
        "team_members",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("team_id", UUID(as_uuid=True), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(50), nullable=False, server_default="member"),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("team_id", "user_id", name="uq_team_members_team_user"),
    )
    op.create_index("idx_team_members_team", "team_members", ["team_id"])
    op.create_index("idx_team_members_user", "team_members", ["user_id"])

    # --- Competitors ---
    op.create_table(
        "competitors",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("domain", sa.String(255)),
        sa.Column("industry", sa.String(100)),
        sa.Column("description", sa.Text),
        sa.Column("logo_url", sa.String(500)),
        sa.Column("status", sa.String(50), nullable=False, server_default="active"),
        sa.Column("tags", JSON, server_default="[]"),
        sa.Column("metadata", JSON, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
    )
    op.create_index("idx_competitors_tenant", "competitors", ["tenant_id"])
    op.create_index("idx_competitors_domain", "competitors", ["tenant_id", "domain"])
    op.create_index("idx_competitors_industry", "competitors", ["tenant_id", "industry"])
    op.create_index("idx_competitors_status", "competitors", ["tenant_id", "status"], postgresql_where=sa.text("deleted_at IS NULL"))
    op.execute("""
        CREATE INDEX idx_competitors_search ON competitors
        USING gin(to_tsvector('english', name || ' ' || COALESCE(description, '')))
    """)

    # --- Data Sources ---
    op.create_table(
        "data_sources",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("source_type", sa.String(50), nullable=False),
        sa.Column("url", sa.String(1000)),
        sa.Column("config", JSON, nullable=False, server_default="{}"),
        sa.Column("schedule", sa.String(100)),
        sa.Column("priority", sa.Integer, server_default="5"),
        sa.Column("status", sa.String(50), nullable=False, server_default="active"),
        sa.Column("last_sync_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_data_sources_tenant", "data_sources", ["tenant_id"])
    op.create_index("idx_data_sources_status", "data_sources", ["tenant_id", "status"])

    # --- Scrape Jobs ---
    op.create_table(
        "scrape_jobs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("source_id", UUID(as_uuid=True), sa.ForeignKey("data_sources.id"), nullable=False),
        sa.Column("competitor_id", UUID(as_uuid=True), sa.ForeignKey("competitors.id")),
        sa.Column("status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("error_message", sa.Text),
        sa.Column("retry_count", sa.Integer, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_scrape_jobs_source", "scrape_jobs", ["source_id"])
    op.create_index("idx_scrape_jobs_status", "scrape_jobs", ["status"])
    op.create_index("idx_scrape_jobs_created", "scrape_jobs", [sa.text("created_at DESC")])

    # --- Scrape Results ---
    op.create_table(
        "scrape_results",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("job_id", UUID(as_uuid=True), sa.ForeignKey("scrape_jobs.id"), nullable=False),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("competitor_id", UUID(as_uuid=True)),
        sa.Column("source_id", UUID(as_uuid=True), nullable=False),
        sa.Column("raw_data", JSON, nullable=False),
        sa.Column("normalized_data", JSON),
        sa.Column("data_hash", sa.String(64)),
        sa.Column("status", sa.String(50), nullable=False, server_default="raw"),
        sa.Column("scraped_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_scrape_results_job", "scrape_results", ["job_id"])
    op.create_index("idx_scrape_results_competitor", "scrape_results", ["competitor_id", sa.text("scraped_at DESC")])
    op.create_index("idx_scrape_results_hash", "scrape_results", ["data_hash"])
    op.create_index("idx_scrape_results_status", "scrape_results", ["status"])

    # --- Competitor Data ---
    op.create_table(
        "competitor_data",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("competitor_id", UUID(as_uuid=True), sa.ForeignKey("competitors.id"), nullable=False),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("data_type", sa.String(100), nullable=False),
        sa.Column("data", JSON, nullable=False),
        sa.Column("confidence_score", sa.Float),
        sa.Column("source_id", UUID(as_uuid=True), sa.ForeignKey("data_sources.id")),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("valid_to", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_competitor_data_competitor", "competitor_data", ["competitor_id"])
    op.create_index("idx_competitor_data_type", "competitor_data", ["competitor_id", "data_type"])

    # --- Competitor Features ---
    op.create_table(
        "competitor_features",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("competitor_id", UUID(as_uuid=True), sa.ForeignKey("competitors.id"), nullable=False),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("feature_name", sa.String(255), nullable=False),
        sa.Column("feature_category", sa.String(100)),
        sa.Column("description", sa.Text),
        sa.Column("status", sa.String(50)),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("source_url", sa.String(1000)),
        sa.Column("metadata", JSON, server_default="{}"),
    )
    op.create_index("idx_competitor_features_competitor", "competitor_features", ["competitor_id"])
    op.create_index("idx_competitor_features_category", "competitor_features", ["competitor_id", "feature_category"])
    op.create_index("idx_competitor_features_status", "competitor_features", ["competitor_id", "status"])

    # --- Reports ---
    op.create_table(
        "reports",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column("report_type", sa.String(50), nullable=False, server_default="competitor_analysis"),
        sa.Column("competitor_ids", ARRAY(UUID(as_uuid=True)), nullable=False),
        sa.Column("date_from", sa.Date),
        sa.Column("date_to", sa.Date),
        sa.Column("parameters", JSON, server_default="{}"),
        sa.Column("result_summary", JSON),
        sa.Column("file_url", sa.String(1000)),
        sa.Column("token_count", sa.Integer),
        sa.Column("cost_cents", sa.Integer),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_reports_tenant", "reports", ["tenant_id"])
    op.create_index("idx_reports_created_by", "reports", ["created_by"])
    op.create_index("idx_reports_status", "reports", ["tenant_id", "status"])
    op.create_index("idx_reports_created", "reports", [sa.text("tenant_id, created_at DESC")])
    op.create_index("idx_reports_type", "reports", ["tenant_id", "report_type"])

    # --- Report Sections ---
    op.create_table(
        "report_sections",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("report_id", UUID(as_uuid=True), sa.ForeignKey("reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("section_type", sa.String(100), nullable=False),
        sa.Column("competitor_id", UUID(as_uuid=True), sa.ForeignKey("competitors.id")),
        sa.Column("content", JSON, nullable=False),
        sa.Column("confidence_score", sa.Float),
        sa.Column("agent_model", sa.String(100)),
        sa.Column("token_count", sa.Integer),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_report_sections_report", "report_sections", ["report_id"])
    op.create_index("idx_report_sections_type", "report_sections", ["report_id", "section_type"])

    # --- Competitor Embeddings (pgvector) ---
    op.create_table(
        "competitor_embeddings",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("competitor_id", UUID(as_uuid=True), sa.ForeignKey("competitors.id"), nullable=False),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("embedding_type", sa.String(50), nullable=False),
        sa.Column("embedding", sa.Text),  # pgvector vector(1536) — actual type set via raw SQL below
        sa.Column("content_hash", sa.String(64)),
        sa.Column("metadata", JSON, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_competitor_embeddings_competitor", "competitor_embeddings", ["competitor_id"])
    op.create_index("idx_competitor_embeddings_type", "competitor_embeddings", ["competitor_id", "embedding_type"])
    # pgvector IVFFlat index — created after data load in production
    op.execute("""
        CREATE INDEX idx_competitor_embeddings_vector ON competitor_embeddings
        USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)
    """)

    # --- Report Embeddings (pgvector) ---
    op.create_table(
        "report_embeddings",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("report_id", UUID(as_uuid=True), sa.ForeignKey("reports.id"), nullable=False),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("section_id", UUID(as_uuid=True), sa.ForeignKey("report_sections.id")),
        sa.Column("embedding", sa.Text),  # pgvector vector(1536)
        sa.Column("content_text", sa.Text),
        sa.Column("content_hash", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_report_embeddings_report", "report_embeddings", ["report_id"])
    op.execute("""
        CREATE INDEX idx_report_embeddings_vector ON report_embeddings
        USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50)
    """)

    # --- Alerts ---
    op.create_table(
        "alerts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("alert_type", sa.String(50), nullable=False),
        sa.Column("competitor_id", UUID(as_uuid=True), sa.ForeignKey("competitors.id")),
        sa.Column("conditions", JSON, nullable=False, server_default="{}"),
        sa.Column("notification_channels", JSON, nullable=False, server_default='["email"]'),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("last_triggered_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_alerts_tenant", "alerts", ["tenant_id"])
    op.create_index("idx_alerts_competitor", "alerts", ["competitor_id"])

    # --- Alert History ---
    op.create_table(
        "alert_history",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("alert_id", UUID(as_uuid=True), sa.ForeignKey("alerts.id"), nullable=False),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("competitor_id", UUID(as_uuid=True)),
        sa.Column("trigger_data", JSON, nullable=False),
        sa.Column("notification_status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column("notified_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_alert_history_alert", "alert_history", ["alert_id"])
    op.create_index("idx_alert_history_created", "alert_history", [sa.text("created_at DESC")])

    # --- Metrics ---
    op.create_table(
        "metrics",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("metric_name", sa.String(100), nullable=False),
        sa.Column("metric_type", sa.String(50), nullable=False),
        sa.Column("unit", sa.String(50)),
        sa.Column("description", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("tenant_id", "metric_name", name="uq_metrics_tenant_name"),
    )
    op.create_index("idx_metrics_tenant", "metrics", ["tenant_id"])

    # --- Metric Time Series ---
    op.create_table(
        "metric_time_series",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("metric_id", UUID(as_uuid=True), sa.ForeignKey("metrics.id"), nullable=False),
        sa.Column("tenant_id", UUID(as_uuid=True), nullable=False),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("tags", JSON, server_default="{}"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_metric_ts_metric", "metric_time_series", ["metric_id", sa.text("recorded_at DESC")])
    op.create_index("idx_metric_ts_tenant", "metric_time_series", ["tenant_id", sa.text("recorded_at DESC")])

    # --- Usage Tracking ---
    op.create_table(
        "usage_tracking",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", UUID(as_uuid=True), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(100)),
        sa.Column("resource_id", UUID(as_uuid=True)),
        sa.Column("metadata", JSON, server_default="{}"),
        sa.Column("token_count", sa.Integer),
        sa.Column("cost_cents", sa.Integer),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_usage_tenant", "usage_tracking", [sa.text("tenant_id, created_at DESC")])
    op.create_index("idx_usage_action", "usage_tracking", ["tenant_id", "action"])
    op.create_index("idx_usage_user", "usage_tracking", ["user_id", sa.text("created_at DESC")])


def downgrade() -> None:
    op.drop_table("usage_tracking")
    op.drop_table("metric_time_series")
    op.drop_table("metrics")
    op.drop_table("alert_history")
    op.drop_table("alerts")
    op.drop_table("report_embeddings")
    op.drop_table("competitor_embeddings")
    op.drop_table("report_sections")
    op.drop_table("reports")
    op.drop_table("competitor_features")
    op.drop_table("competitor_data")
    op.drop_table("scrape_results")
    op.drop_table("scrape_jobs")
    op.drop_table("data_sources")
    op.drop_table("competitors")
    op.drop_table("team_members")
    op.drop_table("teams")
    op.drop_table("users")
    op.drop_table("tenants")
    op.execute("DROP EXTENSION IF EXISTS vector")
