"""
Scrapy items for competitor intelligence data.
"""
import scrapy


class CompetitorProfileItem(scrapy.Item):
    """Company profile data collected from competitor websites."""
    company_name = scrapy.Field()
    domain = scrapy.Field()
    url = scrapy.Field()
    description = scrapy.Field()
    industry = scrapy.Field()
    founded_year = scrapy.Field()
    headquarters = scrapy.Field()
    employee_count = scrapy.Field()
    funding_total = scrapy.Field()
    last_funding_date = scrapy.Field()
    social_links = scrapy.Field()
    collected_at = scrapy.Field()
    source = scrapy.Field()


class PricingDataItem(scrapy.Item):
    """Pricing page data for competitor analysis."""
    company_name = scrapy.Field()
    domain = scrapy.Field()
    url = scrapy.Field()
    plan_name = scrapy.Field()
    plan_price = scrapy.Field()
    billing_period = scrapy.Field()
    features = scrapy.Field()
    currency = scrapy.Field()
    collected_at = scrapy.Field()
    source = scrapy.Field()


class ProductFeatureItem(scrapy.Item):
    """Product/feature data from competitor sites."""
    company_name = scrapy.Field()
    domain = scrapy.Field()
    feature_name = scrapy.Field()
    feature_description = scrapy.Field()
    feature_category = scrapy.Field()
    url = scrapy.Field()
    collected_at = scrapy.Field()
    source = scrapy.Field()


class JobPostingItem(scrapy.Item):
    """Job postings indicating competitor hiring activity."""
    company_name = scrapy.Field()
    domain = scrapy.Field()
    job_title = scrapy.Field()
    department = scrapy.Field()
    location = scrapy.Field()
    remote = scrapy.Field()
    url = scrapy.Field()
    posted_date = scrapy.Field()
    collected_at = scrapy.Field()
    source = scrapy.Field()


class NewsMentionItem(scrapy.Item):
    """News/press mentions for competitor tracking."""
    company_name = scrapy.Field()
    title = scrapy.Field()
    url = scrapy.Field()
    source_name = scrapy.Field()
    published_date = scrapy.Field()
    sentiment = scrapy.Field()
    summary = scrapy.Field()
    collected_at = scrapy.Field()
    source = scrapy.Field()
