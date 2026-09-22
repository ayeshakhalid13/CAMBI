"""Tests for the scraping pipeline orchestrator, storage, and metrics."""

import asyncio
import json
import os
import tempfile
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from scrapers.pipeline import ScrapingPipeline, CompetitorTarget, PipelineReport
from scrapers.storage import ScrapeStorage
from scrapers.metrics import MetricsCollector, metrics
from scrapers.models import ScrapeResult, ScrapeStatus, JobPosting, PricingData, PricingTier, NewsArticle
from scrapers.config import ScraperConfig


# ── Pipeline Tests ────────────────────────────────────────────────────


class TestScrapingPipeline:
    """Test the pipeline orchestrator."""

    def setup_method(self):
        self.config = ScraperConfig(respect_robots_txt=False, max_retries=1)
        self.pipeline = ScrapingPipeline(config=self.config)

    def test_pipeline_report_initial(self):
        """Test PipelineReport initial state."""
        report = PipelineReport()
        assert report.total_items == 0
        assert report.error_rate == 0.0
        assert report.data_loss_rate == 0.0

    def test_pipeline_report_error_rate(self):
        """Test error rate calculation."""
        report = PipelineReport()
        report.total_requests = 100
        report.failed_requests = 3
        report.blocked_requests = 1
        assert report.error_rate == 4.0

    def test_pipeline_report_data_loss(self):
        """Test data loss rate calculation."""
        report = PipelineReport()
        report.total_requests = 100
        report.failed_requests = 2
        assert report.data_loss_rate == 2.0

    def test_pipeline_report_to_dict(self):
        """Test report serialization."""
        report = PipelineReport()
        report.total_items = 50
        report.total_requests = 10
        d = report.to_dict()
        assert d["total_items"] == 50
        assert "error_rate" in d
        assert "data_loss_rate" in d

    def test_competitor_target(self):
        """Test CompetitorTarget dataclass."""
        target = CompetitorTarget(
            name="Acme",
            pricing_url="https://acme.com/pricing",
            careers_url="https://acme.com/careers",
        )
        assert target.name == "Acme"
        assert target.pricing_url == "https://acme.com/pricing"
        assert target.news_keywords == []

    @pytest.mark.asyncio
    async def test_dedup_items(self):
        """Test content-based deduplication."""
        pipeline = ScrapingPipeline(config=self.config)

        items = [
            JobPosting(company="Acme", title="Engineer", url="https://example.com/1"),
            JobPosting(company="Acme", title="Engineer", url="https://example.com/1"),  # duplicate
            JobPosting(company="Acme", title="Designer", url="https://example.com/2"),
        ]

        deduped = pipeline._dedup_items(items)
        assert len(deduped) == 2  # one duplicate removed

    @pytest.mark.asyncio
    async def test_run_all_empty_targets(self):
        """Test pipeline with no targets."""
        report = await self.pipeline.run_all([])
        assert report.total_items == 0
        assert report.error_rate == 0.0

    @pytest.mark.asyncio
    async def test_run_all_with_mock_scrapers(self):
        """Test pipeline with mocked scrapers."""
        target = CompetitorTarget(
            name="TestCo",
            pricing_url="https://testco.com/pricing",
        )

        mock_result = ScrapeResult(
            source="pricing",
            url="https://testco.com/pricing",
            status=ScrapeStatus.SUCCESS,
            items=[
                PricingData(
                    company="TestCo",
                    url="https://testco.com/pricing",
                    tiers=[PricingTier(name="Pro", price=49.0)],
                )
            ],
        )

        with patch.object(
            self.pipeline._scrapers["pricing"], "scrape", new_callable=AsyncMock
        ) as mock_scrape:
            mock_scrape.return_value = mock_result
            report = await self.pipeline.run_all([target])

        assert report.total_items == 1
        assert report.successful_requests == 1


# ── Storage Tests ─────────────────────────────────────────────────────


class TestScrapeStorage:
    """Test SQLite storage layer."""

    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test.db")
        self.storage = ScrapeStorage(self.db_path)

    def teardown_method(self):
        self.storage.close()

    @pytest.mark.asyncio
    async def test_store_and_retrieve(self):
        """Test storing and retrieving scrape results."""
        result = ScrapeResult(
            source="pricing",
            url="https://test.com/pricing",
            status=ScrapeStatus.SUCCESS,
            items=[
                PricingData(
                    company="TestCo",
                    url="https://test.com/pricing",
                    tiers=[PricingTier(name="Pro", price=49.0)],
                )
            ],
        )

        run_id = await self.storage.store("TestCo", result)
        assert run_id is not None

        count = self.storage.get_item_count(days=1)
        assert count == 1

    @pytest.mark.asyncio
    async def test_dedup_across_runs(self):
        """Test deduplication across multiple scrape runs."""
        item = PricingData(
            company="TestCo",
            url="https://test.com/pricing",
            tiers=[PricingTier(name="Pro", price=49.0)],
        )

        result1 = ScrapeResult(
            source="pricing",
            url="https://test.com/pricing",
            status=ScrapeStatus.SUCCESS,
            items=[item],
        )
        result2 = ScrapeResult(
            source="pricing",
            url="https://test.com/pricing",
            status=ScrapeStatus.SUCCESS,
            items=[item],  # same item again
        )

        await self.storage.store("TestCo", result1)
        await self.storage.store("TestCo", result2)

        count = self.storage.get_item_count(days=1)
        assert count == 1  # deduplicated

    @pytest.mark.asyncio
    async def test_competitor_count(self):
        """Test competitor count tracking."""
        result = ScrapeResult(
            source="pricing",
            url="https://test.com/pricing",
            status=ScrapeStatus.SUCCESS,
            items=[PricingData(company="A", url="a.com", tiers=[])],
        )

        await self.storage.store("Company A", result)
        await self.storage.store("Company B", result)

        count = self.storage.get_competitor_count(days=1)
        assert count == 2

    @pytest.mark.asyncio
    async def test_data_loss_rate(self):
        """Test data loss rate calculation."""
        success = ScrapeResult(
            source="pricing", url="a.com", status=ScrapeStatus.SUCCESS, items=[]
        )
        failed = ScrapeResult(
            source="pricing", url="b.com", status=ScrapeStatus.FAILED, items=[]
        )

        await self.storage.store("A", success)
        await self.storage.store("B", success)
        await self.storage.store("C", failed)

        loss_rate = self.storage.get_data_loss_rate(days=1)
        assert abs(loss_rate - 33.33) < 0.1  # 1/3 failed

    @pytest.mark.asyncio
    async def test_source_breakdown(self):
        """Test per-source stats."""
        result = ScrapeResult(
            source="pricing", url="a.com", status=ScrapeStatus.SUCCESS,
            items=[], duration_ms=150.0,
        )
        await self.storage.store("A", result)

        breakdown = self.storage.get_source_breakdown(days=1)
        assert "pricing" in breakdown
        assert breakdown["pricing"]["runs"] == 1


# ── Metrics Tests ─────────────────────────────────────────────────────


class TestMetricsCollector:
    """Test metrics collection."""

    def setup_method(self):
        self.metrics = MetricsCollector()

    def test_counter_inc(self):
        """Test counter increment."""
        self.metrics.inc("test_counter")
        self.metrics.inc("test_counter", value=5)
        assert self.metrics.get_counter("test_counter") == 6

    def test_gauge(self):
        """Test gauge set/get."""
        self.metrics.set_gauge("test_gauge", 42.0)
        assert self.metrics.get_gauge("test_gauge") == 42.0

    def test_histogram(self):
        """Test histogram observations."""
        for v in [10, 20, 30, 40, 50]:
            self.metrics.observe("test_hist", v)

        hist = self.metrics.get_histogram("test_hist")
        assert hist["count"] == 5
        assert hist["avg"] == 30.0
        assert hist["p50"] == 30.0

    def test_labeled_counter(self):
        """Test labeled counters."""
        self.metrics.inc_label("requests", "source", "pricing")
        self.metrics.inc_label("requests", "source", "pricing")
        self.metrics.inc_label("requests", "source", "news")

        labels = self.metrics.get_labels("requests")
        assert labels["source=pricing"] == 2
        assert labels["source=news"] == 1

    def test_record_scrape(self):
        """Test pipeline-specific scrape recording."""
        self.metrics.record_scrape("pricing", "success", 10, 250.0)
        self.metrics.record_scrape("pricing", "failed", 0, 100.0)

        assert self.metrics.get_counter("scrape_total|source=pricing,status=success") == 1
        assert self.metrics.get_counter("scrape_total|source=pricing,status=failed") == 1

    def test_to_json(self):
        """Test JSON export."""
        self.metrics.inc("test")
        self.metrics.set_gauge("gauge", 1.0)
        self.metrics.observe("hist", 42.0)

        json_str = self.metrics.to_json()
        data = json.loads(json_str)
        assert "counters" in data
        assert "gauges" in data
        assert "histograms" in data

    def test_to_prometheus(self):
        """Test Prometheus export."""
        self.metrics.inc("scrape_total", source="pricing", status="success")
        prom = self.metrics.to_prometheus()
        assert "scrape_total" in prom

    def test_reset(self):
        """Test metrics reset."""
        self.metrics.inc("test")
        self.metrics.set_gauge("gauge", 1.0)
        self.metrics.reset()
        assert self.metrics.get_counter("test") == 0
        assert self.metrics.get_gauge("gauge") == 0.0

    def test_check_budget(self):
        """Test budget check."""
        self.metrics.set_gauge("pipeline_cost_estimate_usd", 100.0)
        assert self.metrics.check_budget(500.0) is True
        assert self.metrics.check_budget(50.0) is False
