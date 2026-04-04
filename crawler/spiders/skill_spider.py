from __future__ import annotations

import re

import scrapy
from loguru import logger

from crawler.items import SkillItem
from database.engine import get_session
from database.skill_dao import SkillDAO


class SkillSpider(scrapy.Spider):
    name = "skills"
    allowed_domains = ["wiki.biligame.com"]
    start_urls = ["https://wiki.biligame.com/rocom/%E6%8A%80%E8%83%BD%E5%9B%BE%E9%89%B4"]

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._logged_first_detail = False
        self.crawl_mode = "full"
        self.existing_skill_names: set[str] = set()

    async def start(self):
        self.crawl_mode = self.settings.get("SKILL_CRAWL_MODE", "full").lower()
        game_version = self.settings.get("GAME_VERSION", "0.1.0")
        if self.crawl_mode == "incremental":
            with get_session(game_version, must_exist=False) as session:
                self.existing_skill_names = SkillDAO(session).get_existing_names()
            logger.info("技能爬虫运行模式: 增量更新，数据库已存在 {} 个技能", len(self.existing_skill_names))
        else:
            logger.info("技能爬虫运行模式: 全量更新")
        async for request in super().start():
            yield request

    def parse(self, response: scrapy.http.Response):
        skill_entries: list[dict[str, str]] = []
        for skill_node in response.xpath('//*[@id="CardSelectTr"]//div[@class="rocom_skill_bg new_page_link"]'):
            name = self._first_text(skill_node.xpath("./p/a//text()").getall())
            url = skill_node.xpath("./p/a/@href").get()
            if name and url:
                skill_entries.append({"name": name, "url": response.urljoin(url)})

        logger.info("技能列表抓取完成，共 {} 条", len(skill_entries))
        if not skill_entries:
            logger.warning("技能列表为空，停止技能测试爬取")
            return

        skipped_count = 0
        for skill_entry in skill_entries:
            if self.crawl_mode == "incremental" and skill_entry["name"] in self.existing_skill_names:
                skipped_count += 1
                continue
            yield response.follow(skill_entry["url"], callback=self.parse_detail)
        if self.crawl_mode == "incremental":
            logger.info("技能增量更新跳过 {} 条已存在记录，待抓取 {} 条", skipped_count, len(skill_entries) - skipped_count)

    def parse_detail(self, response: scrapy.http.Response):
        skill = response.xpath('//div[@class="rocom_skill_template_box"]/div[@class="rocom_skill_template_rightBox"]')[
            0
        ]
        power_text = self._normalize_text_list(
            skill.xpath('.//div[@class="rocom_skill_template_skillPower"]//text()').getall()
        )

        item = SkillItem(
            name=self._first_text(skill.xpath('./div[@class="rocom_skill_template_skillName"]/text()').getall()),
            attribute=self._normalize_attribute(
                self._first_text(skill.xpath('.//div[@class="rocom_skill_template_skillAttribute"]//text()').getall())
            ),
            cost=self._parse_int(skill.xpath('.//div[@class="rocom_skill_template_skillConsume"]//text()')[1].get()),
            category=self._first_text(skill.xpath('.//div[@class="rocom_skill_template_skillSort"]//text()').getall()),
            power=self._parse_int(power_text[0] if power_text else ""),
            description="".join(
                self._normalize_text_list(
                    skill.xpath('.//div[@class="rocom_skill_template_skillEffect"]//text()').getall()
                )
            ),
        )
        if not self._logged_first_detail:
            logger.info("第一个技能详情: {}", dict(item))
            self._logged_first_detail = True
        yield item

    @staticmethod
    def _normalize_text_list(values: list[str]) -> list[str]:
        return [value.strip() for value in values if value and value.strip()]

    @classmethod
    def _first_text(cls, values: list[str]) -> str:
        cleaned = cls._normalize_text_list(values)
        return cleaned[0] if cleaned else ""

    @staticmethod
    def _normalize_attribute(value: str) -> str:
        return value.removesuffix("系")

    @staticmethod
    def _parse_int(value: str, default: int = -1) -> int:
        if value == "-":
            return 0
        match = re.search(r"-?\d+", value or "")
        return int(match.group()) if match else default
