"""Tests for competitor API endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_competitors_empty(client: AsyncClient):
    """Test listing competitors returns empty list initially."""
    response = await client.get("/api/v1/competitors")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert data["items"] == []


@pytest.mark.asyncio
async def test_create_competitor(client: AsyncClient):
    """Test creating a new competitor."""
    response = await client.post(
        "/api/v1/competitors",
        json={
            "name": "Test Competitor",
            "domain": "test.com",
            "industry": "Technology",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Competitor"
    assert data["domain"] == "test.com"
    assert "id" in data


@pytest.mark.asyncio
async def test_get_competitor(client: AsyncClient):
    """Test getting a competitor by ID."""
    # Create first
    create_resp = await client.post(
        "/api/v1/competitors",
        json={"name": "Get Test", "domain": "gettest.com"},
    )
    competitor_id = create_resp.json()["id"]

    # Get it
    response = await client.get(f"/api/v1/competitors/{competitor_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Get Test"


@pytest.mark.asyncio
async def test_update_competitor(client: AsyncClient):
    """Test updating a competitor."""
    create_resp = await client.post(
        "/api/v1/competitors",
        json={"name": "Update Test", "domain": "update.com"},
    )
    competitor_id = create_resp.json()["id"]

    response = await client.patch(
        f"/api/v1/competitors/{competitor_id}",
        json={"industry": "Updated Industry"},
    )
    assert response.status_code == 200
    assert response.json()["industry"] == "Updated Industry"


@pytest.mark.asyncio
async def test_delete_competitor(client: AsyncClient):
    """Test deleting a competitor."""
    create_resp = await client.post(
        "/api/v1/competitors",
        json={"name": "Delete Test", "domain": "delete.com"},
    )
    competitor_id = create_resp.json()["id"]

    response = await client.delete(f"/api/v1/competitors/{competitor_id}")
    assert response.status_code == 200

    # Verify deleted
    get_resp = await client.get(f"/api/v1/competitors/{competitor_id}")
    assert get_resp.status_code == 404
