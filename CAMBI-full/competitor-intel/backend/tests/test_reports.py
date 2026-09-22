"""Tests for Report Generation API."""
from datetime import date
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_competitor_ids():
    return [str(uuid4()), str(uuid4())]


class TestReportCreate:
    """POST /api/v1/reports"""

    @patch("app.services.report_service.create_report")
    async def test_create_report_success(self, mock_create, client, sample_competitor_ids):
        report_id = uuid4()
        mock_report = AsyncMock()
        mock_report.id = report_id
        mock_report.title = "Test Report"
        mock_report.report_type = "competitive"
        mock_report.status = "pending"
        mock_report.summary = None
        mock_report.competitor_ids = [str(c) for c in sample_competitor_ids]
        mock_report.date_from = date(2026, 1, 1)
        mock_report.date_to = date(2026, 6, 1)
        mock_report.version = 1
        mock_report.error_count = 0
        mock_report.processing_time_ms = None
        mock_report.completed_at = None
        mock_report.created_at = mock_report.updated_at = mock_report.completed_at
        mock_create.return_value = mock_report

        response = await client.post(
            "/api/v1/reports",
            json={
                "title": "Test Report",
                "report_type": "competitive",
                "competitor_ids": sample_competitor_ids,
                "date_from": "2026-01-01",
                "date_to": "2026-06-01",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Report"
        assert data["status"] == "pending"

    async def test_create_report_missing_competitors(self, client):
        response = await client.post(
            "/api/v1/reports",
            json={
                "title": "Bad Report",
                "report_type": "competitive",
                "competitor_ids": [],
                "date_from": "2026-01-01",
                "date_to": "2026-06-01",
            },
        )
        assert response.status_code == 422

    async def test_create_report_invalid_type(self, client, sample_competitor_ids):
        response = await client.post(
            "/api/v1/reports",
            json={
                "title": "Bad Type",
                "report_type": "invalid_type",
                "competitor_ids": sample_competitor_ids,
                "date_from": "2026-01-01",
                "date_to": "2026-06-01",
            },
        )
        assert response.status_code == 422


class TestReportStatus:
    """GET /api/v1/reports/{id}/status"""

    @patch("app.services.report_service.get_report")
    async def test_status_pending(self, mock_get, client):
        report_id = uuid4()
        mock_report = AsyncMock()
        mock_report.id = report_id
        mock_report.status = "processing"
        mock_report.version = 1
        mock_report.error_count = 0
        mock_report.processing_time_ms = 1500.5
        mock_report.completed_at = None
        mock_get.return_value = mock_report

        response = await client.get(f"/api/v1/reports/{report_id}/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "processing"
        assert data["processing_time_ms"] == 1500.5

    @patch("app.services.report_service.get_report")
    async def test_status_not_found(self, mock_get, client):
        mock_get.return_value = None
        response = await client.get(f"/api/v1/reports/{uuid4()}/status")
        assert response.status_code == 404


class TestReportVersions:
    """GET /api/v1/reports/{id}/versions"""

    @patch("app.services.report_service.get_report_versions")
    @patch("app.services.report_service.get_report")
    async def test_list_versions(self, mock_get, mock_versions, client):
        report_id = uuid4()
        mock_report = AsyncMock()
        mock_report.id = report_id
        mock_get.return_value = mock_report

        v1 = AsyncMock()
        v1.id = uuid4()
        v1.version_number = 2
        v1.snapshot = {"title": "v2"}
        v1.change_summary = "Updated"
        v1.created_at = "2026-06-20T00:00:00"
        mock_versions.return_value = [v1]

        response = await client.get(f"/api/v1/reports/{report_id}/versions")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["version_number"] == 2


class TestReportCache:
    """DELETE /api/v1/reports/{id}/cache"""

    @patch("app.services.report_service.invalidate_cache")
    @patch("app.services.report_service.get_report")
    async def test_delete_cache(self, mock_get, mock_invalidate, client):
        report_id = uuid4()
        mock_report = AsyncMock()
        mock_report.id = report_id
        mock_report.cache_key = "report:abc123"
        mock_get.return_value = mock_report
        mock_invalidate.return_value = True

        response = await client.delete(f"/api/v1/reports/{report_id}/cache")
        assert response.status_code == 200
        data = response.json()
        assert data["cache_key"] == "report:abc123"
