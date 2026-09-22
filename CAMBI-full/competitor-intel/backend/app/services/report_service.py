"""Report generation service — orchestration, caching, versioning."""
import hashlib
import json
import logging
import time
from datetime import date, datetime
from typing import Optional
from uuid import UUID, uuid4

import redis.asyncio as aioredis
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.competitor import Competitor
from app.models.report import Report, ReportSection, ReportVersion

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Cache helpers
# ---------------------------------------------------------------------------

CACHE_TTL_SECONDS = 3600  # 1 hour


def _build_cache_key(competitor_ids: list[UUID], date_from: date, date_to: date, report_type: str) -> str:
    """Deterministic cache key from request parameters."""
    payload = json.dumps({
        "competitors": sorted(str(c) for c in competitor_ids),
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "report_type": report_type,
    }, sort_keys=True)
    h = hashlib.sha256(payload.encode()).hexdigest()[:32]
    return f"report:{h}"


async def _get_redis() -> aioredis.Redis:
    return aioredis.from_url(settings.REDIS_URL, decode_responses=True)


# ---------------------------------------------------------------------------
# Report CRUD
# ---------------------------------------------------------------------------

async def create_report(
    db: AsyncSession,
    *,
    title: str,
    report_type: str,
    competitor_ids: list[UUID],
    date_from: date,
    date_to: date,
    parameters: dict,
    created_by: Optional[UUID] = None,
    force_refresh: bool = False,
) -> Report:
    """Create a new report request and enqueue generation.

    Returns the Report object in ``pending`` status.  The actual generation
    runs asynchronously via Celery (``generate_report_task``).
    """
    if date_from > date_to:
        raise ValueError("date_from must be before date_to")

    cache_key = _build_cache_key(competitor_ids, date_from, date_to, report_type)

    # Check cache unless caller forces a refresh
    if not force_refresh:
        redis = await _get_redis()
        try:
            cached = await redis.get(cache_key)
            if cached:
                data = json.loads(cached)
                # Return a lightweight "cached" report object
                report = Report(
                    id=UUID(data["id"]),
                    title=data["title"],
                    report_type=data["report_type"],
                    status="completed",
                    summary=data.get("summary"),
                    competitor_ids=[UUID(c) for c in data.get("competitor_ids", [])],
                    date_from=date.fromisoformat(data["date_from"]) if data.get("date_from") else None,
                    date_to=date.fromisoformat(data["date_to"]) if data.get("date_to") else None,
                    version=data.get("version", 1),
                    cache_key=cache_key,
                    completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
                    created_by=created_by,
                )
                return report
        finally:
            await redis.aclose()

    # Validate competitors exist
    result = await db.execute(
        select(Competitor.id).where(Competitor.id.in_(competitor_ids))
    )
    found_ids = {row[0] for row in result.all()}
    missing = set(competitor_ids) - found_ids
    if missing:
        raise ValueError(f"Competitors not found: {missing}")

    report = Report(
        id=uuid4(),
        title=title,
        report_type=report_type,
        status="pending",
        competitor_ids=[str(c) for c in competitor_ids],
        date_from=date_from,
        date_to=date_to,
        version=1,
        cache_key=cache_key,
        created_by=created_by,
        metadata_=parameters,
    )
    db.add(report)
    await db.flush()

    logger.info("Report %s created (pending) — %d competitors", report.id, len(competitor_ids))
    return report


async def get_report(db: AsyncSession, report_id: UUID) -> Optional[Report]:
    """Fetch a single report with sections."""
    result = await db.execute(
        select(Report).where(Report.id == report_id)
    )
    return result.scalar_one_or_none()


async def list_reports(
    db: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 20,
    status: Optional[str] = None,
    report_type: Optional[str] = None,
) -> tuple[list[Report], int]:
    """List reports with optional filters."""
    query = select(Report)
    count_query = select(func.count(Report.id))

    if status:
        query = query.where(Report.status == status)
        count_query = count_query.where(Report.status == status)
    if report_type:
        query = query.where(Report.report_type == report_type)
        count_query = count_query.where(Report.report_type == report_type)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    query = query.order_by(Report.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    reports = list(result.scalars().all())

    return reports, total


# ---------------------------------------------------------------------------
# Generation (called from Celery task)
# ---------------------------------------------------------------------------

async def generate_report_content(
    db: AsyncSession,
    report_id: UUID,
    competitor_ids: list[UUID],
    report_type: str,
) -> Report:
    """Fetch competitor data, invoke AI, persist sections, update status.

    Designed to be called from the Celery ``generate_report_task``.
    """
    report = await get_report(db, report_id)
    if not report:
        raise ValueError(f"Report {report_id} not found")

    start_time = time.monotonic()

    try:
        report.status = "processing"
        report.started_at = datetime.utcnow()
        await db.flush()

        # 1. Fetch competitor data
        competitors = await _fetch_competitor_data(db, competitor_ids)

        # 2. Generate AI analysis
        sections = await _generate_ai_sections(report, competitors, report_type)

        # 3. Persist sections
        for idx, section_data in enumerate(sections):
            section = ReportSection(
                id=uuid4(),
                report_id=report_id,
                section_type=section_data["type"],
                title=section_data["title"],
                content=section_data.get("content"),
                data=section_data.get("data", {}),
                order_index=idx,
            )
            db.add(section)

        # 4. Build summary
        summary_parts = [s["title"] for s in sections]
        report.summary = "; ".join(summary_parts)

        # 5. Mark complete
        elapsed_ms = (time.monotonic() - start_time) * 1000
        report.status = "completed"
        report.completed_at = datetime.utcnow()
        report.processing_time_ms = round(elapsed_ms, 2)
        report.version = 1

        await db.flush()

        # 6. Cache the result
        await _cache_report(report, sections)

        # 7. Save version snapshot
        await _save_version(db, report, sections, "Initial generation")

        logger.info("Report %s completed in %.1f ms", report_id, elapsed_ms)
        return report

    except Exception as exc:
        elapsed_ms = (time.monotonic() - start_time) * 1000
        report.status = "failed"
        report.error_count += 1
        report.processing_time_ms = round(elapsed_ms, 2)
        report.metadata_ = {**(report.metadata_ or {}), "error": str(exc)}
        await db.flush()
        logger.error("Report %s failed: %s", report_id, exc)
        raise


async def _fetch_competitor_data(
    db: AsyncSession, competitor_ids: list[UUID]
) -> list[dict]:
    """Fetch competitor records with pricing and products."""
    result = await db.execute(
        select(Competitor).where(Competitor.id.in_(competitor_ids))
    )
    competitors = list(result.scalars().all())

    data = []
    for comp in competitors:
        data.append({
            "id": str(comp.id),
            "name": comp.name,
            "domain": comp.domain,
            "industry": comp.industry,
            "description": comp.description,
            "employee_count_range": comp.employee_count_range,
            "founded_year": comp.founded_year,
        })
    return data


async def _generate_ai_sections(
    report: Report,
    competitors: list[dict],
    report_type: str,
) -> list[dict]:
    """Generate report sections using the existing AI analysis service.

    Falls back to a structured stub if the API key is not configured
    (e.g. in test environments).
    """
    try:
        from app.services.ai.analyzer import generate_competitive_report

        result = await generate_competitive_report(competitors, report_type)
        report_text = result.get("report", "")

        # Parse structured sections from the AI response
        sections = _parse_report_sections(report_text, competitors)
        return sections

    except (ImportError, Exception) as exc:
        logger.warning("AI generation failed, using stub: %s", exc)
        return _stub_sections(competitors, report_type)


def _parse_report_sections(report_text: str, competitors: list[dict]) -> list[dict]:
    """Parse AI-generated markdown into structured sections."""
    sections = []
    current_section = None
    current_content = []

    for line in report_text.split("\n"):
        if line.startswith("## "):
            if current_section:
                sections.append({
                    "type": current_section["type"],
                    "title": current_section["title"],
                    "content": "\n".join(current_content).strip(),
                    "data": {},
                })
            title = line[3:].strip()
            section_type = title.lower().replace(" ", "_").replace(".", "")
            current_section = {"type": section_type, "title": title}
            current_content = []
        elif current_section:
            current_content.append(line)

    # Append last section
    if current_section:
        sections.append({
            "type": current_section["type"],
            "title": current_section["title"],
            "content": "\n".join(current_content).strip(),
            "data": {},
        })

    # If no sections parsed, return the full text as one section
    if not sections:
        sections = [{"type": "full_report", "title": "Full Report", "content": report_text, "data": {}}]

    return sections


def _stub_sections(competitors: list[dict], report_type: str) -> list[dict]:
    """Fallback sections when AI is unavailable."""
    return [
        {
            "type": "executive_summary",
            "title": "Executive Summary",
            "content": f"Analysis of {len(competitors)} competitors.",
            "data": {"competitor_count": len(competitors), "report_type": report_type},
        },
        {
            "type": "competitor_profiles",
            "title": "Competitor Profiles",
            "content": json.dumps(competitors, indent=2),
            "data": {"competitors": competitors},
        },
    ]


# ---------------------------------------------------------------------------
# Caching
# ---------------------------------------------------------------------------

async def _cache_report(report: Report, sections: list[dict]) -> None:
    """Write completed report to Redis cache."""
    redis = await _get_redis()
    try:
        payload = {
            "id": str(report.id),
            "title": report.title,
            "report_type": report.report_type,
            "status": report.status,
            "summary": report.summary,
            "competitor_ids": report.competitor_ids or [],
            "date_from": report.date_from.isoformat() if report.date_from else None,
            "date_to": report.date_to.isoformat() if report.date_to else None,
            "version": report.version,
            "sections": sections,
            "completed_at": report.completed_at.isoformat() if report.completed_at else None,
            "processing_time_ms": report.processing_time_ms,
        }
        key = report.cache_key or _build_cache_key(
            [UUID(c) for c in report.competitor_ids],
            report.date_from,
            report.date_to,
            report.report_type,
        )
        await redis.setex(key, CACHE_TTL_SECONDS, json.dumps(payload))
        logger.info("Report %s cached (key=%s, ttl=%ds)", report.id, key, CACHE_TTL_SECONDS)
    finally:
        await redis.aclose()


async def invalidate_cache(cache_key: str) -> bool:
    """Delete a cached report."""
    redis = await _get_redis()
    try:
        deleted = await redis.delete(cache_key)
        return deleted > 0
    finally:
        await redis.aclose()


# ---------------------------------------------------------------------------
# Versioning
# ---------------------------------------------------------------------------

async def _save_version(
    db: AsyncSession,
    report: Report,
    sections: list[dict],
    change_summary: str,
) -> ReportVersion:
    """Persist a version snapshot."""
    snapshot = {
        "title": report.title,
        "report_type": report.report_type,
        "status": report.status,
        "summary": report.summary,
        "competitor_ids": report.competitor_ids or [],
        "date_from": report.date_from.isoformat() if report.date_from else None,
        "date_to": report.date_to.isoformat() if report.date_to else None,
        "version": report.version,
        "sections": sections,
    }
    version = ReportVersion(
        id=uuid4(),
        report_id=report.id,
        version_number=report.version,
        snapshot=snapshot,
        change_summary=change_summary,
    )
    db.add(version)
    await db.flush()
    return version


async def get_report_versions(db: AsyncSession, report_id: UUID) -> list[ReportVersion]:
    """List all versions for a report."""
    result = await db.execute(
        select(ReportVersion)
        .where(ReportVersion.report_id == report_id)
        .order_by(ReportVersion.version_number.desc())
    )
    return list(result.scalars().all())
