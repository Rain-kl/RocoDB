from __future__ import annotations

import argparse

from loguru import logger
from scrapy.crawler import CrawlerProcess
from scrapy.utils.log import configure_logging
from scrapy.utils.project import get_project_settings
from twisted.internet import defer

from crawler.spiders.pet_spider import PetSpider
from crawler.spiders.skill_spider import SkillSpider


def run(game_version: str = "0.1.0", proxy_url: str | None = None) -> None:
    configure_logging({"LOG_FORMAT": "%(levelname)s: %(message)s"})
    settings = get_project_settings()
    settings.set("GAME_VERSION", game_version, priority="cmdline")
    if proxy_url:
        settings.set("PROXY_URL", proxy_url, priority="cmdline")

    process = CrawlerProcess(settings)
    logger.info("开始全量爬虫，数据库版本: {}，代理: {}", game_version, proxy_url or "直连")

    @defer.inlineCallbacks
    def crawl():
        yield process.crawl(SkillSpider)
        yield process.crawl(PetSpider)

    crawl()
    process.start()
    logger.info("全量爬虫完成，数据库版本: {}", game_version)


def main() -> None:
    parser = argparse.ArgumentParser(description="运行 RocoDB 全量 Scrapy 爬虫")
    parser.add_argument("--game-version", default="0.1.0", help="目标数据库版本号")
    parser.add_argument("--proxy", default="", help="代理地址，例如 http://127.0.0.1:7890")
    args = parser.parse_args()
    run(args.game_version, args.proxy or None)


if __name__ == "__main__":
    main()
