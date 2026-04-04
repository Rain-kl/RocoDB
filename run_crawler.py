from __future__ import annotations

import argparse

from loguru import logger
from scrapy.crawler import CrawlerProcess
from scrapy.utils.log import configure_logging
from scrapy.utils.project import get_project_settings
from twisted.internet import defer

from crawler.spiders.pet_spider import PetSpider
from crawler.spiders.skill_spider import SkillSpider


def run(
    game_version: str = "0.1.0",
    proxy_url: str | None = None,
    skill_mode: str = "incremental",
    pet_mode: str = "full",
) -> None:
    configure_logging({"LOG_FORMAT": "%(levelname)s: %(message)s"})
    settings = get_project_settings()
    settings.set("GAME_VERSION", game_version, priority="cmdline")
    settings.set("SKILL_CRAWL_MODE", skill_mode, priority="cmdline")
    settings.set("PET_CRAWL_MODE", pet_mode, priority="cmdline")
    if proxy_url:
        settings.set("PROXY_URL", proxy_url, priority="cmdline")

    process = CrawlerProcess(settings)
    logger.info(
        "开始爬虫，数据库版本: {}，技能模式: {}，宠物模式: {}，代理: {}",
        game_version,
        skill_mode,
        pet_mode,
        proxy_url or "直连",
    )

    @defer.inlineCallbacks
    def crawl():
        yield process.crawl(SkillSpider)
        yield process.crawl(PetSpider)

    crawl()
    process.start()
    logger.info("爬虫完成，数据库版本: {}，技能模式: {}，宠物模式: {}", game_version, skill_mode, pet_mode)


def main() -> None:
    parser = argparse.ArgumentParser(description="运行 RocoDB Scrapy 爬虫")
    parser.add_argument("--game-version", default="0.1.0", help="目标数据库版本号")
    parser.add_argument("--proxy", default="", help="代理地址，例如 http://127.0.0.1:7890")
    parser.add_argument(
        "--skill-mode",
        choices=["full", "incremental"],
        default="incremental",
        help="技能爬虫模式: full=全量更新, incremental=增量更新",
    )
    parser.add_argument(
        "--pet-mode",
        choices=["full", "incremental"],
        default="full",
        help="宠物爬虫模式: full=全量更新, incremental=增量更新",
    )
    args = parser.parse_args()
    run(args.game_version, args.proxy or None, args.skill_mode, args.pet_mode)


if __name__ == "__main__":
    main()
