"""SQLAlchemy models for Competitor Intelligence SaaS."""

from app.models.base import Base
from app.models.tenant import Tenant
from app.models.user import User
from app.models.team import Team, TeamMember
from app.models.competitor import (
    Competitor,
    CompetitorData,
    CompetitorFeature,
    CompetitorEmbedding,
)
from app.models.data_source import DataSource, ScrapeJob, ScrapeResult
from app.models.report import Report, ReportSection, ReportEmbedding
from app.models.alert import Alert, AlertHistory
from app.models.metrics import Metric, MetricTimeSeries, UsageTracking

__all__ = [
    "Base",
    "Tenant",
    "User",
    "Team",
    "TeamMember",
    "Competitor",
    "CompetitorData",
    "CompetitorFeature",
    "CompetitorEmbedding",
    "DataSource",
    "ScrapeJob",
    "ScrapeResult",
    "Report",
    "ReportSection",
    "ReportEmbedding",
    "Alert",
    "AlertHistory",
    "Metric",
    "MetricTimeSeries",
    "UsageTracking",
]
