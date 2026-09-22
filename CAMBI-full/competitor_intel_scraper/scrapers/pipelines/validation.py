"""
Validation pipeline — ensures required fields are present before item persists.
"""
import logging
import scrapy

logger = logging.getLogger(__name__)

REQUIRED_FIELDS = {
    "CompetitorProfileItem": ["company_name", "domain", "url"],
    "PricingDataItem": ["company_name", "domain", "url"],
    "ProductFeatureItem": ["company_name", "feature_name"],
    "JobPostingItem": ["company_name", "job_title", "url"],
    "NewsMentionItem": ["title", "url"],
}


class Pipeline:
    def open_spider(self, spider):
        self.stats = {"valid": 0, "dropped": 0}

    def process_item(self, item, spider):
        item_class = item.__class__.__name__
        required = REQUIRED_FIELDS.get(item_class, [])

        missing = [f for f in required if not item.get(f)]
        if missing:
            self.stats["dropped"] += 1
            logger.debug(f"Dropping {item_class}: missing {missing}")
            raise scrapy.exceptions.DropItem(
                f"Missing required fields: {missing}"
            )

        self.stats["valid"] += 1
        return item

    def close_spider(self, spider):
        logger.info(
            f"Validation pipeline: {self.stats['valid']} valid, "
            f"{self.stats['dropped']} dropped"
        )
