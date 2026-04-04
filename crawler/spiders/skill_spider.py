from __future__ import annotations

import re

import scrapy
from loguru import logger

from crawler.items import SkillItem


class SkillSpider(scrapy.Spider):
    name = "skills"
    allowed_domains = ["wiki.biligame.com"]
    start_urls = ["https://wiki.biligame.com/rocom/%E6%8A%80%E8%83%BD%E5%9B%BE%E9%89%B4"]

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._logged_first_detail = False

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

        for skill_entry in skill_entries:
            yield response.follow(skill_entry["url"], callback=self.parse_detail)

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
