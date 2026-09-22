"""Competitor Pydantic schemas."""
from datetime import datetime
from pydantic import BaseModel, Field


class PricingCreate(BaseModel):
    product_name: str
    plan_name: str | None = None
    price_monthly: float | None = None
    price_annual: float | None = None
    currency: str = "USD"
    features: list[str] = []
    source_url: str | None = None


class PricingResponse(PricingCreate):
    id: str
    competitor_id: str
    scraped_at: datetime

    model_config = {"from_attributes": True}


class CompetitorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    domain: str = Field(..., min_length=1, max_length=255)
    industry: str | None = None
    description: str | None = None
    logo_url: str | None = None
    headquarters: str | None = None
    founded_year: str | None = None
    employee_count: str | None = None
    funding_total: float | None = None


class CompetitorUpdate(BaseModel):
    name: str | None = None
    domain: str | None = None
    industry: str | None = None
    description: str | None = None
    logo_url: str | None = None
    headquarters: str | None = None
    founded_year: str | None = None
    employee_count: str | None = None
    funding_total: float | None = None


class CompetitorResponse(BaseModel):
    id: str
    name: str
    domain: str
    industry: str | None
    description: str | None
    logo_url: str | None
    headquarters: str | None
    founded_year: str | None
    employee_count: str | None
    funding_total: float | None
    created_at: datetime
    updated_at: datetime
    pricing: list[PricingResponse] = []

    model_config = {"from_attributes": True}


class CompetitorListResponse(BaseModel):
    items: list[CompetitorResponse]
    total: int
    page: int
    page_size: int
