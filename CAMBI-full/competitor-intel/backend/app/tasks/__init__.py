"""Celery tasks for background job processing."""
from app.tasks.scraping import scrape_competitor_task, generate_report_task

__all__ = ["scrape_competitor_task", "generate_report_task"]
