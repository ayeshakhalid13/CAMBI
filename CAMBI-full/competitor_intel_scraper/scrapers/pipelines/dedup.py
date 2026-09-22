"""
Dedup pipeline — drops duplicate items based on (source, url, collected_at) key.
"""
import hashlib
import logging

logger = logging.getLogger(__name__)


class Pipeline:
    def open_spider(self, spider):
        self.seen = set()
        self.count = 0

    def process_item(self, item, spider):
        key_parts = [
            str(item.get("source", "")),
            str(item.get("url", "")),
            str(item.get("collected_at", "")),
        ]
        key = hashlib.md5("|".join(key_parts).encode()).hexdigest()

        if key in self.seen:
            self.count += 1
            raise scrapy.exceptions.DropItem(f"Duplicate item: {key[:8]}")

        self.seen.add(key)
        return item

    def close_spider(self, spider):
        logger.info(f"Dedup pipeline: {self.count} duplicates dropped")
